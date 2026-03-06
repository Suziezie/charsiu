import React, { useCallback, useEffect, useRef } from 'react';
import {
  SafeAreaView,
  StatusBar,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import * as FileSystem from 'expo-file-system';
import { useConversationStore } from '../stores/conversationStore';
import { useSettingsStore } from '../stores/settingsStore';
import { wsService } from '../services/websocket.service';
import { audioService } from '../services/audio.service';
import { VoiceButton } from '../components/VoiceButton';
import { WaveformVisualizer } from '../components/WaveformVisualizer';
import { TranscriptionDisplay } from '../components/TranscriptionDisplay';
import { DialectSelector } from '../components/DialectSelector';
import { getDialectInfo } from '../constants/dialects';
import { ServerMessage, DialectType } from '../types/messages.types';

interface HomeScreenProps {
  onNavigateSettings: () => void;
}

export const HomeScreen: React.FC<HomeScreenProps> = ({ onNavigateSettings }) => {
  const {
    sessionId,
    recordingState,
    currentTranscription,
    currentResponse,
    error,
    setSessionId,
    setRecordingState,
    setTranscription,
    setResponse,
    addMessage,
    setError,
  } = useConversationStore();

  const { selectedDialect, setSelectedDialect } = useSettingsStore();
  const sessionIdRef = useRef<string>(sessionId || generateSessionId());

  useEffect(() => {
    if (!sessionId) {
      const newId = generateSessionId();
      sessionIdRef.current = newId;
      setSessionId(newId);
    }
  }, [sessionId, setSessionId]);

  // WebSocket 连接和消息处理
  useEffect(() => {
    wsService.connect();

    // 发送初始化消息
    wsService.send({
      type: 'init',
      session_id: sessionIdRef.current,
      dialect: selectedDialect,
    });

    const unsubscribe = wsService.onMessage((message: ServerMessage) => {
      switch (message.type) {
        case 'greeting':
          // 处理开场白消息
          console.log('[HomeScreen] 收到开场白:', message.text);
          setResponse(message.text);
          break;

        case 'transcription_complete':
          setTranscription(message.text);
          addMessage({
            id: Date.now().toString(),
            role: 'user',
            text: message.text,
            dialect: message.dialect,
            timestamp: Date.now(),
          });
          break;

        case 'llm_chunk':
          // 处理流式 LLM 响应块
          if (!message.done) {
            setResponse(prev => (prev || '') + message.chunk);
          }
          break;

        case 'llm_response':
          setResponse(message.text);
          break;

        case 'audio_response':
          console.log('[HomeScreen] 收到 audio_response:', {
            format: message.audio_format,
            duration: message.duration_ms,
            dataSize: message.audio_data?.length || 0,
          });
          addMessage({
            id: Date.now().toString(),
            role: 'assistant',
            text: message.text,
            dialect: selectedDialect,
            audioData: message.audio_data,
            timestamp: Date.now(),
          });
          setRecordingState('playing');
          // Play the audio
          console.log('[HomeScreen] 调用 audioService.playBase64Audio...');
          audioService
            .playBase64Audio(message.audio_data, message.audio_format)
            .then(() => {
              console.log('[HomeScreen] 音频播放完成');
              setRecordingState('idle');
            })
            .catch((err) => {
              console.error('[HomeScreen] Audio playback error:', err);
              setRecordingState('idle');
            });
          break;

        case 'error':
          setError(message.message);
          break;
      }
    });

    return () => {
      unsubscribe();
      wsService.disconnect();
    };
  }, [selectedDialect]);

  const handlePressIn = useCallback(async () => {
    setError(null);
    setTranscription(null);
    setResponse(null);
    setRecordingState('recording');

    // Notify server
    wsService.send({
      type: 'start_recording',
      session_id: sessionIdRef.current,
      timestamp: Date.now(),
    });

    // Also set the dialect
    wsService.send({
      type: 'set_dialect',
      session_id: sessionIdRef.current,
      dialect: selectedDialect,
    });

    // Start recording
    try {
      await audioService.startRecording();
    } catch (err) {
      console.error('Recording start error:', err);
      setError('Failed to start recording');
    }
  }, [selectedDialect, setError, setRecordingState, setTranscription, setResponse]);

  const handlePressOut = useCallback(async () => {
    setRecordingState('processing');

    try {
      const uri = await audioService.stopRecording();

      if (uri) {
        // Read recorded file as base64
        const base64 = await FileSystem.readAsStringAsync(uri, {
          encoding: 'base64',
        });

        // Send audio as a single chunk
        wsService.send({
          type: 'audio_chunk',
          session_id: sessionIdRef.current,
          sequence: 0,
          audio_data: base64,
          format: 'pcm_16khz_16bit_mono',
        });

        // Signal end of recording
        wsService.send({
          type: 'stop_recording',
          session_id: sessionIdRef.current,
          timestamp: Date.now(),
        });
      }
    } catch (err) {
      console.error('Recording stop error:', err);
      setError('Failed to process recording');
    }
  }, [setRecordingState, setError]);

  const handleDialectChange = useCallback(
    (dialect: DialectType) => {
      setSelectedDialect(dialect);
      if (sessionIdRef.current) {
        wsService.send({
          type: 'set_dialect',
          session_id: sessionIdRef.current,
          dialect,
        });
      }
    },
    [setSelectedDialect],
  );

  const dialectInfo = getDialectInfo(selectedDialect);

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar barStyle="dark-content" />

      {/* Header */}
      <View style={styles.header}>
        <View>
          <Text style={styles.title}>叉烧</Text>
          <Text style={styles.subtitle}>Char Siu</Text>
        </View>
        <TouchableOpacity style={styles.settingsBtn} onPress={onNavigateSettings}>
          <Text style={styles.settingsIcon}>⚙️</Text>
        </TouchableOpacity>
      </View>

      {/* Dialect selector */}
      <DialectSelector
        selectedDialect={selectedDialect}
        onSelect={handleDialectChange}
      />

      {/* Current dialect indicator */}
      <View style={styles.dialectIndicator}>
        <Text style={styles.dialectIndicatorText}>
          {dialectInfo.emoji} 当前: {dialectInfo.displayName}
        </Text>
      </View>

      {/* Waveform */}
      <WaveformVisualizer
        isActive={recordingState === 'recording'}
        color={recordingState === 'recording' ? '#FF3B30' : '#FF6B35'}
      />

      {/* Transcription & Response */}
      <TranscriptionDisplay
        userText={currentTranscription}
        responseText={currentResponse}
        isProcessing={recordingState === 'processing'}
      />

      {/* Error display */}
      {error && (
        <View style={styles.errorContainer}>
          <Text style={styles.errorText}>{error}</Text>
        </View>
      )}

      {/* Voice button */}
      <VoiceButton
        recordingState={recordingState}
        onPressIn={handlePressIn}
        onPressOut={handlePressOut}
      />

      <View style={styles.footer} />
    </SafeAreaView>
  );
};

function generateSessionId(): string {
  return 'session_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8);
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#FFFFFF',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingTop: 10,
    paddingBottom: 6,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#FF6B35',
  },
  subtitle: {
    fontSize: 12,
    color: '#999',
    marginTop: -2,
  },
  settingsBtn: {
    padding: 8,
  },
  settingsIcon: {
    fontSize: 24,
  },
  dialectIndicator: {
    alignItems: 'center',
    paddingVertical: 4,
  },
  dialectIndicatorText: {
    fontSize: 13,
    color: '#666',
  },
  errorContainer: {
    marginHorizontal: 20,
    padding: 10,
    backgroundColor: '#FFF0F0',
    borderRadius: 8,
    marginBottom: 8,
  },
  errorText: {
    color: '#FF3B30',
    fontSize: 13,
    textAlign: 'center',
  },
  footer: {
    height: 30,
  },
});
