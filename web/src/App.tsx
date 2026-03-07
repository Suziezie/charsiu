import { useState, useEffect } from 'react';
import { HomePage } from './pages/HomePage';
import { SettingsPage } from './pages/SettingsPage';
import { WelcomePage } from './pages/WelcomePage';
import { ChatHistoryList } from './components/ChatHistoryList';
import { getI18n } from './constants/i18n';
import { useSettingsStore } from './stores/settingsStore';
import { useChatHistoryStore } from './stores/chatHistoryStore';
import { useConversationStore } from './stores/conversationStore';
import './App.css';

type Page = 'home' | 'settings' | 'history';

function App() {
  const [currentPage, setCurrentPage] = useState<Page>('home');
  const [hasStarted, setHasStarted] = useState(false);
  const { language } = useSettingsStore();
  const t = getI18n(language);
  const { activeSessionId, setActiveSession, createNewSession } = useChatHistoryStore();
  const { reset } = useConversationStore();

  // 检查是否已经启动过（用于页面刷新时直接显示主界面）
  useEffect(() => {
    const started = sessionStorage.getItem('app_started');
    if (started === 'true') {
      setHasStarted(true);
    }
  }, []);

  const handleStart = () => {
    setHasStarted(true);
    sessionStorage.setItem('app_started', 'true');
  };

  const handleSelectSession = (sessionId: string) => {
    setActiveSession(sessionId);
    setCurrentPage('home');
  };

  // 创建新对话
  const handleNewChat = () => {
    console.log('创建新对话');
    // 先重置对话状态，清空当前显示
    reset();
    // 创建新的空会话（不传参数，使用默认标题）
    const newSessionId = createNewSession();
    setActiveSession(newSessionId);
    // 切换到主页
    setCurrentPage('home');
    // 强制更新标题显示
    setTimeout(() => {
      window.dispatchEvent(new Event('resize'));
    }, 10);
  };

  return (
    <div className="app-container">
      {/* 如果未启动，显示欢迎页面 */}
      {!hasStarted ? (
        <WelcomePage onStart={handleStart} />
      ) : (
        <>
          {/* 左边栏 */}
          <aside className="sidebar">
            <div className="sidebar-header">
              <h1 className="sidebar-title">{t.appName}</h1>
              <span className="sidebar-subtitle">Char Siu</span>
            </div>

            <nav className="sidebar-nav">
              <button
                className={`nav-item ${currentPage === 'home' ? 'active' : ''}`}
                onClick={() => setCurrentPage('home')}
              >
                💬 {t.home}
              </button>

              <div className="nav-divider"></div>

              <div className="nav-item nav-label">
                📋 {t.chatHistory}
              </div>

              {/* 聊天记录列表 */}
              <div className="sidebar-chat-history">
                <ChatHistoryList
                  activeSessionId={activeSessionId}
                  onSelectSession={handleSelectSession}
                />
              </div>
            </nav>

            {/* 底部导航 */}
            <div className="sidebar-footer">
              <button
                className={`nav-item ${currentPage === 'settings' ? 'active' : ''}`}
                onClick={() => setCurrentPage('settings')}
              >
                ⚙️ {t.settings}
              </button>
            </div>
          </aside>

          {/* 主内容区 */}
          <main className="main-content">
            {currentPage === 'home' && (
              <HomePage
                activeSessionId={activeSessionId}
                onNewChat={handleNewChat}
              />
            )}
            {currentPage === 'settings' && <SettingsPage onBack={() => setCurrentPage('home')} />}
          </main>
        </>
      )}
    </div>
  );
}

export default App;
