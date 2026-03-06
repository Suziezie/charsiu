import React from 'react';
import { StyleSheet, Text, View } from 'react-native';

interface TranscriptionDisplayProps {
  userText: string | null;
  responseText: string | null;
  isProcessing: boolean;
}

export const TranscriptionDisplay: React.FC<TranscriptionDisplayProps> = ({
  userText,
  responseText,
  isProcessing,
}) => {
  if (!userText && !responseText && !isProcessing) {
    return (
      <View style={styles.container}>
        <Text style={styles.placeholder}>按住下方按钮，开始与叉烧对话</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {userText && (
        <View style={styles.bubble}>
          <Text style={styles.label}>你说</Text>
          <Text style={styles.userText}>{userText}</Text>
        </View>
      )}

      {isProcessing && !responseText && (
        <View style={[styles.bubble, styles.responseBubble]}>
          <Text style={styles.label}>叉烧</Text>
          <Text style={styles.processingText}>思考中...</Text>
        </View>
      )}

      {responseText && (
        <View style={[styles.bubble, styles.responseBubble]}>
          <Text style={styles.label}>叉烧</Text>
          <Text style={styles.responseText}>{responseText}</Text>
        </View>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 20,
    paddingVertical: 10,
    justifyContent: 'flex-end',
  },
  placeholder: {
    textAlign: 'center',
    color: '#999',
    fontSize: 16,
    marginBottom: 40,
  },
  bubble: {
    backgroundColor: '#F0F0F0',
    borderRadius: 16,
    padding: 14,
    marginBottom: 12,
    maxWidth: '90%',
    alignSelf: 'flex-end',
  },
  responseBubble: {
    backgroundColor: '#FFF3ED',
    alignSelf: 'flex-start',
  },
  label: {
    fontSize: 11,
    color: '#999',
    marginBottom: 4,
    fontWeight: '500',
  },
  userText: {
    fontSize: 16,
    color: '#333',
    lineHeight: 22,
  },
  responseText: {
    fontSize: 16,
    color: '#FF6B35',
    lineHeight: 22,
  },
  processingText: {
    fontSize: 16,
    color: '#FF9500',
    fontStyle: 'italic',
  },
});
