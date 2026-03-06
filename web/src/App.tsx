import { useState } from 'react';
import { HomePage } from './pages/HomePage';
import { SettingsPage } from './pages/SettingsPage';
import { ChatHistoryList } from './components/ChatHistoryList';
import { getI18n } from './constants/i18n';
import { useSettingsStore } from './stores/settingsStore';
import { useChatHistoryStore } from './stores/chatHistoryStore';
import { useConversationStore } from './stores/conversationStore';
import './App.css';

type Page = 'home' | 'settings' | 'history';

function App() {
  const [currentPage, setCurrentPage] = useState<Page>('home');
  const { language } = useSettingsStore();
  const t = getI18n(language);
  const { activeSessionId, setActiveSession, createNewSession, getSessionById } = useChatHistoryStore();
  const { reset } = useConversationStore();

  const handleSelectSession = (sessionId: string) => {
    setActiveSession(sessionId);
    setCurrentPage('home');
  };

  // 生成会话标题（根据语言）
  const generateTitle = (firstMessage: string): string => {
    const maxLength = 20;
    if (firstMessage.length <= maxLength) {
      return firstMessage;
    }
    return firstMessage.substring(0, maxLength) + '...';
  };

  // 获取当前会话标题
  const getCurrentSessionTitle = (): string => {
    // 使用 i18n 的欢迎语，会自动随语言变化
    const welcomeText = t.welcomeMessage;

    if (!activeSessionId) {
      console.log('无 activeSessionId，显示欢迎语');
      return welcomeText;
    }
    const session = getSessionById(activeSessionId);
    if (!session) {
      console.log('会话不存在，显示欢迎语');
      return welcomeText;
    }
    // 如果是默认标题"新对话"或"新對話"，显示欢迎语
    if (session.title === '新对话' || session.title === '新對話') {
      console.log('会话标题是新对话，显示欢迎语');
      return welcomeText;
    }
    // 如果有原始第一条消息，根据当前语言重新生成标题
    if (session.originalFirstMessage) {
      const regeneratedTitle = generateTitle(session.originalFirstMessage);
      console.log('根据语言重新生成标题:', regeneratedTitle);
      return regeneratedTitle;
    }
    console.log('显示实际会话标题:', session.title);
    return session.title;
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
            onSelectSession={handleSelectSession}
            onNewChat={handleNewChat}
            currentTitle={getCurrentSessionTitle()}
          />
        )}
        {currentPage === 'settings' && <SettingsPage onBack={() => setCurrentPage('home')} />}
      </main>
    </div>
  );
}

export default App;
