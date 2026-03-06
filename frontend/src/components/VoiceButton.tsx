import React, { useCallback, useRef } from 'react';
import {
  Animated,
  GestureResponderEvent,
  StyleSheet,
  View,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import { RecordingState } from '../types/messages.types';

interface VoiceButtonProps {
  recordingState: RecordingState;
  onPressIn: () => void;
  onPressOut: () => void;
}

export const VoiceButton: React.FC<VoiceButtonProps> = ({
  recordingState,
  onPressIn,
  onPressOut,
}) => {
  const scaleAnim = useRef(new Animated.Value(1)).current;
  const pulseAnim = useRef(new Animated.Value(1)).current;
  const pulseRef = useRef<Animated.CompositeAnimation | null>(null);

  const startPulse = useCallback(() => {
    const animation = Animated.loop(
      Animated.sequence([
        Animated.timing(pulseAnim, {
          toValue: 1.3,
          duration: 800,
          useNativeDriver: true,
        }),
        Animated.timing(pulseAnim, {
          toValue: 1,
          duration: 800,
          useNativeDriver: true,
        }),
      ]),
    );
    pulseRef.current = animation;
    animation.start();
  }, [pulseAnim]);

  const stopPulse = useCallback(() => {
    if (pulseRef.current) {
      pulseRef.current.stop();
      pulseRef.current = null;
    }
    pulseAnim.setValue(1);
  }, [pulseAnim]);

  const handlePressIn = useCallback(
    (_: GestureResponderEvent) => {
      Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
      Animated.spring(scaleAnim, {
        toValue: 0.9,
        useNativeDriver: true,
      }).start();
      startPulse();
      onPressIn();
    },
    [scaleAnim, startPulse, onPressIn],
  );

  const handlePressOut = useCallback(
    (_: GestureResponderEvent) => {
      Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
      Animated.spring(scaleAnim, {
        toValue: 1,
        useNativeDriver: true,
      }).start();
      stopPulse();
      onPressOut();
    },
    [scaleAnim, stopPulse, onPressOut],
  );

  const isRecording = recordingState === 'recording';
  const isProcessing = recordingState === 'processing';
  const isPlaying = recordingState === 'playing';
  const isDisabled = isProcessing || isPlaying;

  const getButtonColor = () => {
    if (isRecording) return '#FF3B30';
    if (isProcessing) return '#FF9500';
    if (isPlaying) return '#34C759';
    return '#FF6B35';
  };

  const getIcon = () => {
    if (isProcessing) return '...';
    if (isPlaying) return '🔊';
    return '🎤';
  };

  return (
    <View style={styles.container}>
      {/* Pulse ring */}
      <Animated.View
        style={[
          styles.pulseRing,
          {
            backgroundColor: isRecording ? 'rgba(255, 59, 48, 0.2)' : 'transparent',
            transform: [{ scale: pulseAnim }],
          },
        ]}
      />
      {/* Main button */}
      <Animated.View
        onStartShouldSetResponder={() => !isDisabled}
        onResponderGrant={handlePressIn}
        onResponderRelease={handlePressOut}
        style={[
          styles.button,
          {
            backgroundColor: getButtonColor(),
            transform: [{ scale: scaleAnim }],
            opacity: isDisabled ? 0.6 : 1,
          },
        ]}
      >
        <Animated.Text style={styles.icon}>{getIcon()}</Animated.Text>
        <Animated.Text style={styles.label}>
          {isRecording
            ? '松开结束'
            : isProcessing
            ? '处理中...'
            : isPlaying
            ? '播放中'
            : '按住说话'}
        </Animated.Text>
      </Animated.View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    justifyContent: 'center',
    height: 180,
  },
  pulseRing: {
    position: 'absolute',
    width: 140,
    height: 140,
    borderRadius: 70,
  },
  button: {
    width: 120,
    height: 120,
    borderRadius: 60,
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 8,
  },
  icon: {
    fontSize: 36,
  },
  label: {
    color: '#FFFFFF',
    fontSize: 13,
    fontWeight: '600',
    marginTop: 4,
  },
});
