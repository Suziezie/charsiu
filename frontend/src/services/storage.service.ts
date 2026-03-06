import AsyncStorage from '@react-native-async-storage/async-storage';
import { DialectType } from '../types/messages.types';

const KEYS = {
  DIALECT: 'charsiu_dialect',
  SESSION_ID: 'charsiu_session_id',
};

class StorageService {
  async getDialect(): Promise<DialectType | null> {
    const value = await AsyncStorage.getItem(KEYS.DIALECT);
    return value as DialectType | null;
  }

  async setDialect(dialect: DialectType): Promise<void> {
    await AsyncStorage.setItem(KEYS.DIALECT, dialect);
  }

  async getSessionId(): Promise<string | null> {
    return AsyncStorage.getItem(KEYS.SESSION_ID);
  }

  async setSessionId(sessionId: string): Promise<void> {
    await AsyncStorage.setItem(KEYS.SESSION_ID, sessionId);
  }
}

export const storageService = new StorageService();
