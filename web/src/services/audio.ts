import { CONFIG } from '../constants/config';

/**
 * 浏览器端音频录制和播放服务
 * 使用 Web Audio API 直接录制 PCM 数据
 */
class AudioService {
  private audioContext: AudioContext | null = null;
  private mediaStream: MediaStream | null = null;
  private sourceNode: MediaStreamAudioSourceNode | null = null;
  private processorNode: ScriptProcessorNode | null = null;
  private highPassFilter: BiquadFilterNode | null = null;
  private audioChunks: Float32Array[] = [];
  private currentAudio: HTMLAudioElement | null = null;
  private _isRecording = false;
  private _currentVolume = 0;
  private _volumeCallback: ((volume: number) => void) | null = null;

  get isRecording(): boolean {
    return this._isRecording;
  }

  get currentVolume(): number {
    return this._currentVolume;
  }

  /**
   * 注册音量变化回调，录音期间实时推送 RMS 音量 (0.0 ~ 1.0)
   */
  onVolumeChange(callback: ((volume: number) => void) | null): void {
    this._volumeCallback = callback;
  }

  /**
   * 请求麦克风权限
   */
  async requestPermission(): Promise<boolean> {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
      return true;
    } catch (e) {
      console.error('[Audio] Permission denied:', e);
      return false;
    }
  }

  /**
   * 开始录音 - 使用 Web Audio API 直接获取 PCM 数据
   */
  async startRecording(): Promise<void> {
    console.log('[Audio] Starting recording...');
    const hasPermission = await this.requestPermission();
    if (!hasPermission) {
      throw new Error('Microphone permission not granted');
    }

    // 获取麦克风流
    this.mediaStream = await navigator.mediaDevices.getUserMedia({
      audio: {
        sampleRate: CONFIG.AUDIO.SAMPLE_RATE,
        channelCount: CONFIG.AUDIO.CHANNELS,
        echoCancellation: true,
        noiseSuppression: true,
      },
    });

    // 创建 AudioContext
    this.audioContext = new AudioContext({
      sampleRate: CONFIG.AUDIO.SAMPLE_RATE,
    });

    // 创建源节点
    this.sourceNode = this.audioContext.createMediaStreamSource(this.mediaStream);

    // 创建高通滤波器，去除 80Hz 以下低频噪声
    this.highPassFilter = this.audioContext.createBiquadFilter();
    this.highPassFilter.type = 'highpass';
    this.highPassFilter.frequency.value = CONFIG.AUDIO.HIGH_PASS_FREQUENCY;
    this.highPassFilter.Q.value = 0.707; // Butterworth

    // 创建 ScriptProcessorNode 来处理音频数据
    // bufferSize = 4096, 1 个输入通道, 1 个输出通道
    this.processorNode = this.audioContext.createScriptProcessor(4096, 1, 1);

    this.audioChunks = [];

    // 处理音频数据
    this.processorNode.onaudioprocess = (event) => {
      const inputData = event.inputBuffer.getChannelData(0);

      // 计算 RMS 音量
      let sumSq = 0;
      for (let i = 0; i < inputData.length; i++) {
        sumSq += inputData[i] * inputData[i];
      }
      const rms = Math.sqrt(sumSq / inputData.length);

      // EMA 平滑
      const smoothing = CONFIG.AUDIO.VOLUME_SMOOTHING;
      this._currentVolume = smoothing * rms + (1 - smoothing) * this._currentVolume;
      if (this._volumeCallback) {
        this._volumeCallback(this._currentVolume);
      }

      // Noise gate: RMS 低于阈值时清零
      if (rms < CONFIG.AUDIO.NOISE_GATE_THRESHOLD) {
        this.audioChunks.push(new Float32Array(inputData.length)); // 全零
      } else {
        this.audioChunks.push(new Float32Array(inputData));
      }
    };

    // 连接节点: source → highpass → processor → destination
    this.sourceNode.connect(this.highPassFilter);
    this.highPassFilter.connect(this.processorNode);
    this.processorNode.connect(this.audioContext.destination);

    this._isRecording = true;
    console.log('[Audio] Recording started');
  }

  /**
   * 停止录音并返回 base64 编码的 PCM 音频数据
   */
  async stopRecording(): Promise<string | null> {
    console.log('[Audio] Stopping recording...');

    if (!this._isRecording || !this.audioContext) {
      console.log('[Audio] No active recording');
      return null;
    }

    // 断开节点
    this.processorNode?.disconnect();
    this.highPassFilter?.disconnect();
    this.sourceNode?.disconnect();

    // 停止所有音轨
    this.mediaStream?.getTracks().forEach((track) => track.stop());

    // 关闭 AudioContext
    await this.audioContext.close();

    this._isRecording = false;

    console.log(`[Audio] Recording stopped, chunks: ${this.audioChunks.length}`);

    if (this.audioChunks.length === 0) {
      console.warn('[Audio] No audio data recorded');
      return null;
    }

    // 合并所有音频块
    const totalLength = this.audioChunks.reduce((sum, chunk) => sum + chunk.length, 0);
    const audioData = new Float32Array(totalLength);
    let offset = 0;
    for (const chunk of this.audioChunks) {
      audioData.set(chunk, offset);
      offset += chunk.length;
    }

    console.log(`[Audio] Total samples: ${audioData.length}, duration: ${(audioData.length / CONFIG.AUDIO.SAMPLE_RATE).toFixed(2)}s`);

    // 转换为 16-bit PCM
    const pcmData = new Int16Array(audioData.length);
    for (let i = 0; i < audioData.length; i++) {
      const s = Math.max(-1, Math.min(1, audioData[i]));
      pcmData[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
    }

    // 转换为 base64
    const uint8Array = new Uint8Array(pcmData.buffer);
    let binary = '';
    for (let i = 0; i < uint8Array.length; i++) {
      binary += String.fromCharCode(uint8Array[i]);
    }
    const base64 = btoa(binary);

    console.log(`[Audio] PCM converted, base64 length: ${base64.length}`);

    // 清理
    this.audioChunks = [];
    this.processorNode = null;
    this.highPassFilter = null;
    this.sourceNode = null;
    this.mediaStream = null;
    this.audioContext = null;
    this._currentVolume = 0;
    this._volumeCallback = null;

    return base64;
  }

  /**
   * 播放 base64 编码的音频
   */
  async playBase64Audio(base64Data: string, format: string): Promise<void> {
    await this.stopPlayback();

    console.log(`[Audio] playBase64Audio 开始: format=${format}, dataLength=${base64Data.length}`);

    return new Promise((resolve, reject) => {
      try {
        // 标准化格式名称
        const normalizedFormat = format.toLowerCase().trim();
        
        // 将 base64 转换为 Uint8Array
        const byteCharacters = atob(base64Data);
        const byteNumbers = new Array(byteCharacters.length);
        for (let i = 0; i < byteCharacters.length; i++) {
          byteNumbers[i] = byteCharacters.charCodeAt(i);
        }
        const byteArray = new Uint8Array(byteNumbers);

        let blob: Blob;
        let mimeType: string;
        
        // 根据格式处理音频数据
        if (normalizedFormat === 'wav') {
          // WAV 格式直接使用
          mimeType = 'audio/wav';
          blob = new Blob([byteArray], { type: mimeType });
        } else if (normalizedFormat === 'mp3' || normalizedFormat === 'mpeg') {
          mimeType = 'audio/mpeg';
          blob = new Blob([byteArray], { type: mimeType });
        } else if (normalizedFormat === 'pcm') {
          // PCM 需要添加 WAV 头
          mimeType = 'audio/wav';
          const wavBytes = this._addWavHeader(byteArray);
          blob = new Blob([new Uint8Array(wavBytes)], { type: mimeType });
        } else {
          // 默认按 WAV 处理
          mimeType = 'audio/wav';
          blob = new Blob([byteArray], { type: mimeType });
        }
        
        const blobUrl = URL.createObjectURL(blob);
        
        console.log(`[Audio] 创建 Blob URL: mimeType=${mimeType}, blobSize=${blob.size}`);
        
        const audio = new Audio(blobUrl);
        this.currentAudio = audio;

        audio.onloadedmetadata = () => {
          console.log(`[Audio] 元数据加载完成: duration=${audio.duration}s`);
        };

        audio.onloadeddata = () => {
          console.log(`[Audio] 数据加载完成: duration=${audio.duration}s, readyState=${audio.readyState}`);
        };

        audio.oncanplay = () => {
          console.log('[Audio] 可以开始播放');
        };

        audio.onplay = () => {
          console.log('[Audio] 开始播放');
        };

        audio.onended = () => {
          console.log('[Audio] 播放结束');
          URL.revokeObjectURL(blobUrl);
          this.currentAudio = null;
          resolve();
        };

        audio.onerror = (e) => {
          const errorMsg = audio.error 
            ? `code=${audio.error.code}, message=${audio.error.message}`
            : 'unknown error';
          console.error(`[Audio] 播放错误: ${errorMsg}`, e);
          URL.revokeObjectURL(blobUrl);
          this.currentAudio = null;
          reject(new Error(`Audio error: ${errorMsg}`));
        };

        // 尝试播放
        console.log('[Audio] 调用 audio.play()...');
        audio.play()
          .then(() => {
            console.log('[Audio] play() 成功');
          })
          .catch((err) => {
            console.error('[Audio] play() 失败:', err);
            // 可能是自动播放策略限制，尝试用户交互后播放
            reject(err);
          });

        // 超时保护
        setTimeout(() => {
          if (this.currentAudio === audio && audio.paused) {
            console.warn('[Audio] 播放超时，音频可能未开始');
          }
        }, 5000);

      } catch (e) {
        console.error('[Audio] 异常:', e);
        reject(e);
      }
    });
  }

  /**
   * 为 PCM 数据添加 WAV 头
   */
  private _addWavHeader(pcmData: Uint8Array): Uint8Array {
    const sampleRate = CONFIG.AUDIO.SAMPLE_RATE;
    const numChannels = CONFIG.AUDIO.CHANNELS;
    const bitsPerSample = CONFIG.AUDIO.BITS_PER_SAMPLE;
    const byteRate = sampleRate * numChannels * bitsPerSample / 8;
    const blockAlign = numChannels * bitsPerSample / 8;
    const pcmLength = pcmData.length;

    // WAV 文件头 (44 bytes)
    const wavHeader = new ArrayBuffer(44);
    const view = new DataView(wavHeader);

    // RIFF header
    this.writeString(view, 0, 'RIFF');
    view.setUint32(4, 36 + pcmLength, true);
    this.writeString(view, 8, 'WAVE');

    // fmt chunk
    this.writeString(view, 12, 'fmt ');
    view.setUint32(16, 16, true); // chunk size
    view.setUint16(20, 1, true); // audio format (PCM)
    view.setUint16(22, numChannels, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, byteRate, true);
    view.setUint16(32, blockAlign, true);
    view.setUint16(34, bitsPerSample, true);

    // data chunk
    this.writeString(view, 36, 'data');
    view.setUint32(40, pcmLength, true);

    // 合并 header 和 PCM 数据
    const headerBytes = new Uint8Array(wavHeader);
    const wavBytes = new Uint8Array(44 + pcmLength);
    wavBytes.set(headerBytes, 0);
    wavBytes.set(pcmData, 44);
    
    return wavBytes;
  }

  private writeString(view: DataView, offset: number, str: string): void {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  }

  /**
   * 停止播放
   */
  async stopPlayback(): Promise<void> {
    if (this.currentAudio) {
      this.currentAudio.pause();
      this.currentAudio = null;
    }
  }

}

export const audioService = new AudioService();
