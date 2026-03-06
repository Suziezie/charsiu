import { Audio, AVPlaybackStatus } from 'expo-av';
import * as FileSystem from 'expo-file-system';
import { Platform } from 'react-native';
import { CONFIG } from '../constants/config';

class AudioService {
  private recording: Audio.Recording | null = null;
  private sound: Audio.Sound | null = null;
  private isRecording = false;
  private audioQueue: Array<{ base64: string; format: string }> = [];
  private isPlaying = false;

  async requestPermissions(): Promise<boolean> {
    const { status } = await Audio.requestPermissionsAsync();
    return status === 'granted';
  }

  async startRecording(): Promise<void> {
    const hasPermission = await this.requestPermissions();
    if (!hasPermission) {
      throw new Error('Microphone permission not granted');
    }

    await Audio.setAudioModeAsync({
      allowsRecordingIOS: true,
      playsInSilentModeIOS: true,
    });

    const { recording } = await Audio.Recording.createAsync({
      android: {
        extension: '.wav',
        outputFormat: Audio.AndroidOutputFormat.DEFAULT,
        audioEncoder: Audio.AndroidAudioEncoder.DEFAULT,
        sampleRate: CONFIG.AUDIO.SAMPLE_RATE,
        numberOfChannels: CONFIG.AUDIO.CHANNELS,
        bitRate: CONFIG.AUDIO.SAMPLE_RATE * CONFIG.AUDIO.BITS_PER_SAMPLE,
      },
      ios: {
        extension: '.wav',
        outputFormat: Audio.IOSOutputFormat.LINEARPCM,
        audioQuality: Audio.IOSAudioQuality.HIGH,
        sampleRate: CONFIG.AUDIO.SAMPLE_RATE,
        numberOfChannels: CONFIG.AUDIO.CHANNELS,
        bitRate: CONFIG.AUDIO.SAMPLE_RATE * CONFIG.AUDIO.BITS_PER_SAMPLE,
        linearPCMBitDepth: CONFIG.AUDIO.BITS_PER_SAMPLE,
        linearPCMIsBigEndian: false,
        linearPCMIsFloat: false,
      },
      web: {},
    });

    this.recording = recording;
    this.isRecording = true;
  }

  async stopRecording(): Promise<string | null> {
    if (!this.recording || !this.isRecording) {
      return null;
    }

    this.isRecording = false;
    await this.recording.stopAndUnloadAsync();

    const uri = this.recording.getURI();
    this.recording = null;
    return uri;
  }

  /**
   * 将音频加入播放队列
   */
  queueAudio(base64Data: string, format: string): void {
    console.log(`[Audio] 加入播放队列: format=${format}, size=${base64Data.length}`);
    this.audioQueue.push({ base64: base64Data, format });
    this.processQueue();
  }

  /**
   * 直接播放 base64 音频 (兼容旧接口)
   */
  async playBase64Audio(base64Data: string, format: string): Promise<void> {
    console.log(`[Audio] playBase64Audio called: format=${format}, size=${base64Data.length}`);
    return this.playAudioInternal(base64Data, format);
  }

  private async processQueue(): Promise<void> {
    if (this.isPlaying || this.audioQueue.length === 0) {
      return;
    }

    const item = this.audioQueue.shift();
    if (!item) return;

    this.isPlaying = true;
    try {
      await this.playAudioInternal(item.base64, item.format);
    } finally {
      this.isPlaying = false;
      // 继续处理队列
      this.processQueue();
    }
  }

  private async playAudioInternal(base64Data: string, format: string): Promise<void> {
    await this.stopPlayback();

    // 设置音频模式为播放模式
    try {
      await Audio.setAudioModeAsync({
        allowsRecordingIOS: false,
        playsInSilentModeIOS: true,
        staysActiveInBackground: false,
        shouldDuckAndroid: true,
        playThroughEarpieceAndroid: false,
      });
      console.log('[Audio] 音频模式已设置为播放模式');
    } catch (e) {
      console.error('[Audio] 设置音频模式失败:', e);
    }

    // 将 base64 写入临时文件
    const extension = format === 'mp3' ? 'mp3' : format === 'wav' ? 'wav' : 'audio';
    const tempFile = `${FileSystem.cacheDirectory}tts_response_${Date.now()}.${extension}`;

    try {
      console.log(`[Audio] 写入临时文件: ${tempFile}`);
      await FileSystem.writeAsStringAsync(tempFile, base64Data, {
        encoding: FileSystem.EncodingType.Base64,
      });

      // 验证文件
      const fileInfo = await FileSystem.getInfoAsync(tempFile);
      console.log(`[Audio] 临时文件信息: exists=${fileInfo.exists}, size=${(fileInfo as any).size || 'unknown'}`);

      if (!fileInfo.exists) {
        throw new Error('临时文件写入失败');
      }

      console.log('[Audio] 创建 Sound 对象...');
      const { sound, status } = await Audio.Sound.createAsync(
        { uri: tempFile },
        { shouldPlay: false, volume: 1.0 },
      );

      this.sound = sound;
      console.log('[Audio] Sound 对象创建成功, 初始状态:', JSON.stringify(status));

      // 等待播放完成的 Promise
      return new Promise<void>((resolve, reject) => {
        let hasResolved = false;

        const cleanup = async () => {
          if (!hasResolved) {
            hasResolved = true;
            await this.stopPlayback();
            FileSystem.deleteAsync(tempFile, { idempotent: true }).catch(() => {});
          }
        };

        sound.setOnPlaybackStatusUpdate((status: AVPlaybackStatus) => {
          if (!status.isLoaded) {
            if ('error' in status) {
              console.error('[Audio] 播放错误:', status.error);
              cleanup().then(() => reject(new Error(status.error)));
            }
            return;
          }

          if (status.didJustFinish) {
            console.log('[Audio] 播放完成');
            cleanup().then(resolve);
          }
        });

        // 开始播放
        console.log('[Audio] 开始播放...');
        sound.playAsync()
          .then(() => {
            console.log('[Audio] playAsync 调用成功');
          })
          .catch((err) => {
            console.error('[Audio] playAsync 失败:', err);
            cleanup().then(() => reject(err));
          });

        // 超时保护 (30秒)
        setTimeout(() => {
          if (!hasResolved) {
            console.warn('[Audio] 播放超时');
            cleanup().then(resolve);
          }
        }, 30000);
      });

    } catch (err) {
      console.error('[Audio] 播放过程错误:', err);
      FileSystem.deleteAsync(tempFile, { idempotent: true }).catch(() => {});
      throw err;
    }
  }

  async stopPlayback(): Promise<void> {
    if (this.sound) {
      try {
        const status = await this.sound.getStatusAsync();
        if (status.isLoaded) {
          await this.sound.stopAsync();
        }
        await this.sound.unloadAsync();
      } catch (e) {
        console.warn('[Audio] 停止播放时出错:', e);
      }
      this.sound = null;
    }
  }

  getIsRecording(): boolean {
    return this.isRecording;
  }

  getIsPlaying(): boolean {
    return this.isPlaying;
  }
}

export const audioService = new AudioService();
