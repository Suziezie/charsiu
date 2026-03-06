import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { DialectType } from '../types/messages.types';
import { DIALECTS, DialectInfo } from '../constants/dialects';

interface DialectSelectorProps {
  selectedDialect: DialectType;
  onSelect: (dialect: DialectType) => void;
}

export const DialectSelector: React.FC<DialectSelectorProps> = ({
  selectedDialect,
  onSelect,
}) => {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>选择方言</Text>
      <View style={styles.grid}>
        {DIALECTS.map((dialect: DialectInfo) => (
          <TouchableOpacity
            key={dialect.type}
            style={[
              styles.chip,
              selectedDialect === dialect.type && styles.chipSelected,
            ]}
            onPress={() => onSelect(dialect.type)}
          >
            <Text style={styles.emoji}>{dialect.emoji}</Text>
            <Text
              style={[
                styles.chipText,
                selectedDialect === dialect.type && styles.chipTextSelected,
              ]}
            >
              {dialect.displayName}
            </Text>
          </TouchableOpacity>
        ))}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    paddingVertical: 16,
  },
  title: {
    fontSize: 14,
    fontWeight: '600',
    color: '#666',
    marginBottom: 12,
    paddingHorizontal: 20,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: 16,
    gap: 8,
  },
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 20,
    backgroundColor: '#F0F0F0',
    gap: 6,
  },
  chipSelected: {
    backgroundColor: '#FF6B35',
  },
  emoji: {
    fontSize: 16,
  },
  chipText: {
    fontSize: 14,
    color: '#333',
    fontWeight: '500',
  },
  chipTextSelected: {
    color: '#FFFFFF',
  },
});
