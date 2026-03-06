import React, { useState } from 'react';
import { HomeScreen } from './src/screens/HomeScreen';
import { SettingsScreen } from './src/screens/SettingsScreen';

type Screen = 'home' | 'settings';

export default function App() {
  const [currentScreen, setCurrentScreen] = useState<Screen>('home');

  if (currentScreen === 'settings') {
    return <SettingsScreen onBack={() => setCurrentScreen('home')} />;
  }

  return (
    <HomeScreen onNavigateSettings={() => setCurrentScreen('settings')} />
  );
}
