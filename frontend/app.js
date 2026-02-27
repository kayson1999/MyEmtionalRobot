/**
 * 情感机器人前端 - 主逻辑
 * 支持登录态：已登录用户携带 JWT Token，未登录使用临时访客身份
 * 支持多会话：每个会话独立保存消息历史和情绪状态
 */

// ===== 配置 =====
const API_BASE_URL = `http://9.135.101.140:8000`;
const API_CHAT_SIMPLE = `${API_BASE_URL}/chat/simple`;
const API_SESSIONS = `${API_BASE_URL}/chat/sessions`;
const API_SESSION_TITLE = (sid) => `${API_BASE_URL}/chat/sessions/${sid}/title`;
const API_SESSION_HISTORY = (sid) => `${API_BASE_URL}/chat/sessions/${sid}/history`;
const API_LOGIN = `${API_BASE_URL}/auth/login`;
const API_REGISTER = `${API_BASE_URL}/auth/register`;
const API_ME = `${API_BASE_URL}/auth/me`;

// ===== 情绪映射 =====
const EMOTION_MAP = {
  happy:     { icon: '😊', label: '开心', color: '#fdcb6e' },
  sad:       { icon: '😢', label: '难过', color: '#74b9ff' },
  angry:     { icon: '😠', label: '愤怒', color: '#ff7675' },
  anxious:   { icon: '😰', label: '焦虑', color: '#a29bfe' },
  excited:   { icon: '🎉', label: '兴奋', color: '#00cec9' },
  confused:  { icon: '🤔', label: '困惑', color: '#f9ca24' },
  frustrated:{ icon: '😤', label: '沮丧', color: '#e17055' },
  lonely:    { icon: '😔', label: '孤独', color: '#636e72' },
  grateful:  { icon: '🙏', label: '感激', color: '#00b894' },
  neutral:   { icon: '😐', label: '平静', color: '#b2bec3' },
};

// ===== 多会话状态 =====
// sessions: Map<localId, SessionState>
// localId: 未确认服务端ID前用临时key，收到session_id后更新
/**
 * SessionState = {
 *   sessionId: string | null,        // 服务端返回的真实 session_id，发送第一条消息后才有
 *   title: string,                   // 会话标题（取第一条用户消息前20字）
 *   messages: Array<MsgNode>,        // 消息节点列表（存 innerHTML 快照）
 *   messageCount: number,
 *   emotion: string | null,          // 最近一条消息的主导情绪
 *   emotionIntensity: number | null,
 *   emotionDistribution: Object | null, // 多情绪比例分布 {emotion: ratio}
 *   suggestions: string[],
 *   createdAt: number,               // 时间戳
 * }
 */
let sessions = new Map();   // localId → SessionState
let activeLocalId = null;        // 当前激活的 localId
let localIdCounter = 0;           // 自增，生成 localId

// 登录态
let authToken = localStorage.getItem('foru_token') || null;
let currentUser = null;  // { user_id, username, nickname }

let isLoading = false;

// ===== DOM 元素（在 init() 中赋值） =====
let chatMessages, messageInput, sendBtn, newSessionBtn, deepThinkingToggle;
let statusDot, statusText, sessionIdEl, messageCountEl;
let emotionPlaceholder, emotionDisplay;
let suggestionsList;
let guestPanel, userPanel, userNickname, userIdText;
let openLoginBtn, openRegisterBtn, logoutBtn, historySection, sessionHistoryList;
let loginModal, registerModal, closeLoginBtn, closeRegisterBtn;
let loginSubmitBtn, registerSubmitBtn, switchToRegister, switchToLogin;
let loginError, registerError;
let localSessionList;  // 本地会话列表容器

// ===== 初始化 =====
async function init() {
  chatMessages = document.getElementById('chatMessages');
  messageInput = document.getElementById('messageInput');
  sendBtn = document.getElementById('sendBtn');
  newSessionBtn = document.getElementById('newSessionBtn');
  deepThinkingToggle = document.getElementById('deepThinkingToggle');
  statusDot = document.getElementById('statusDot');
  statusText = document.getElementById('statusText');
  sessionIdEl = document.getElementById('sessionId');
  messageCountEl = document.getElementById('messageCount');

  // 情绪面板元素
  emotionPlaceholder = document.getElementById('emotionPlaceholder');
  emotionDisplay = document.getElementById('emotionDisplay');

  suggestionsList
  suggestionsList = document.getElementById('suggestionsList');
  guestPanel = document.getElementById('guestPanel');
  userPanel = document.getElementById('userPanel');
  userNickname = document.getElementById('userNickname');
  userIdText = document.getElementById('userIdText');
  openLoginBtn = document.getElementById('openLoginBtn');
  openRegisterBtn = document.getElementById('openRegisterBtn');
  logoutBtn = document.getElementById('logoutBtn');
  historySection = document.getElementById('historySection');
  sessionHistoryList = document.getElementById('sessionHistoryList');
  localSessionList = document.getElementById('localSessionList');
  loginModal = document.getElementById('loginModal');
  registerModal = document.getElementById('registerModal');
  closeLoginBtn = document.getElementById('closeLoginBtn');
  closeRegisterBtn = document.getElementById('closeRegisterBtn');
  loginSubmitBtn = document.getElementById('loginSubmitBtn');
  registerSubmitBtn = document.getElementById('registerSubmitBtn');
  switchToRegister = document.getElementById('switchToRegister');
  switchToLogin = document.getElementById('switchToLogin');
  loginError = document.getElementById('loginError');
  registerError = document.getElementById('registerError');

  if (!openLoginBtn || !openRegisterBtn || !loginModal || !registerModal) {
    console.error('[ForU] 关键DOM元素未找到，请检查HTML结构');
    return;
  }

  // 聊天事件
  messageInput.addEventListener('keydown', handleKeyDown);
  messageInput.addEventListener('input', autoResize);
  sendBtn.addEventListener('click', sendMessage);
  newSessionBtn.addEventListener('click', createNewSession);

  // 弹窗事件
  openLoginBtn.addEventListener('click', () => openModal(loginModal));
  openRegisterBtn.addEventListener('click', () => openModal(registerModal));
  closeLoginBtn.addEventListener('click', () => closeModal(loginModal));
  closeRegisterBtn.addEventListener('click', () => closeModal(registerModal));
  loginModal.addEventListener('click', (e) => { if (e.target === loginModal) closeModal(loginModal); });
  registerModal.addEventListener('click', (e) => { if (e.target === registerModal) closeModal(registerModal); });
  switchToRegister.addEventListener('click', (e) => { e.preventDefault(); closeModal(loginModal); openModal(registerModal); });
  switchToLogin.addEventListener('click', (e) => { e.preventDefault(); closeModal(registerModal); openModal(loginModal); });

  // 登录/注册提交
  loginSubmitBtn.addEventListener('click', handleLogin);
  registerSubmitBtn.addEventListener('click', handleRegister);
  document.getElementById('loginPassword').addEventListener('keydown', (e) => { if (e.key === 'Enter') handleLogin(); });
  document.getElementById('registerPassword').addEventListener('keydown', (e) => { if (e.key === 'Enter') handleRegister(); });

  // 退出登录
  logoutBtn.addEventListener('click', handleLogout);

  // 创建初始会话
  createNewSession();

  // 恢复登录态
  if (authToken) {
    await restoreAuth();
  }
}

// ===== 弹窗控制 =====
function openModal(modal) { modal.classList.add('active'); }
function closeModal(modal) {
  modal.classList.remove('active');
  loginError.textContent = '';
  registerError.textContent = '';
}

// ===== 恢复登录态 =====
async function restoreAuth() {
  try {
    const res = await fetch(API_ME, {
      headers: { 'Authorization': `Bearer ${authToken}` },
    });
    if (res.ok) {
      const user = await res.json();
      if (!user.user_id.startsWith('guest_')) {
        setLoggedIn(user);
        await loadSessionHistory();
        return;
      }
    }
  } catch (_) { }
  clearAuth();
}

// ===== 登录处理 =====
async function handleLogin() {
  const username = document.getElementById('loginUsername').value.trim();
  const password = document.getElementById('loginPassword').value;
  loginError.textContent = '';

  if (!username || !password) {
    loginError.textContent = '请填写帐号和密码';
    return;
  }

  loginSubmitBtn.disabled = true;
  loginSubmitBtn.textContent = '登录中...';

  try {
    const res = await fetch(API_LOGIN, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      loginError.textContent = data.detail || '登录失败';
      return;
    }
    authToken = data.access_token;
    localStorage.setItem('foru_token', authToken);
    setLoggedIn(data.user);
    closeModal(loginModal);
    showToast(`欢迎回来，${data.user.nickname || data.user.username}！`, 'success');
    await loadSessionHistory();
  } catch (e) {
    loginError.textContent = '网络错误，请稍后重试';
  } finally {
    loginSubmitBtn.disabled = false;
    loginSubmitBtn.textContent = '登 录';
  }
}

// 帐号/密码合法字符校验
const SAFE_PATTERN = /^[A-Za-z0-9_]+$/;

// ===== 注册处理 =====
async function handleRegister() {
  const username = document.getElementById('registerUsername').value.trim();
  const nickname = document.getElementById('registerNickname').value.trim();
  const password = document.getElementById('registerPassword').value;
  registerError.textContent = '';

  if (!username || !password) {
    registerError.textContent = '请填写帐号和密码';
    return;
  }
  if (username.length < 3 || username.length > 20) {
    registerError.textContent = '帐号长度需在 3-20 位之间';
    return;
  }
  if (!SAFE_PATTERN.test(username)) {
    registerError.textContent = '帐号只能包含字母、数字和下划线，不能含特殊字符';
    return;
  }
  if (password.length < 6 || password.length > 30) {
    registerError.textContent = '密码长度需在 6-30 位之间';
    return;
  }
  if (!SAFE_PATTERN.test(password)) {
    registerError.textContent = '密码只能包含字母、数字和下划线，不能含特殊字符';
    return;
  }

  registerSubmitBtn.disabled = true;
  registerSubmitBtn.textContent = '注册中...';

  try {
    const res = await fetch(API_REGISTER, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password, nickname: nickname || null }),
    });
    const data = await res.json();
    if (!res.ok) {
      registerError.textContent = data.detail || '注册失败';
      return;
    }
    authToken = data.access_token;
    localStorage.setItem('foru_token', authToken);
    setLoggedIn(data.user);
    closeModal(registerModal);
    showToast(`注册成功，欢迎 ${data.user.nickname || data.user.username}！`, 'success');
    await loadSessionHistory();
  } catch (e) {
    registerError.textContent = '网络错误，请稍后重试';
  } finally {
    registerSubmitBtn.disabled = false;
    registerSubmitBtn.textContent = '注 册';
  }
}

// ===== 退出登录 =====
function handleLogout() {
  clearAuth();
  // 清空所有本地会话，重新开始
  sessions.clear();
  activeLocalId = null;
  createNewSession();
  showToast('已退出登录', 'info');
}

// ===== 设置已登录状态 =====
function setLoggedIn(user) {
  currentUser = user;
  guestPanel.style.display = 'none';
  userPanel.style.display = 'block';
  historySection.style.display = 'block';
  userNickname.textContent = user.nickname || user.username;
  userIdText.textContent = `@${user.username}`;
}

// ===== 清除登录态 =====
function clearAuth() {
  authToken = null;
  currentUser = null;
  localStorage.removeItem('foru_token');
  guestPanel.style.display = 'block';
  userPanel.style.display = 'none';
  historySection.style.display = 'none';
  sessionHistoryList.innerHTML = '<p class="placeholder-text">暂无历史会话</p>';
}

// ===== 加载服务端历史会话 =====
async function loadSessionHistory() {
  if (!authToken) {
    console.log('loadSessionHistory: 没有认证token');
    return;
  }
  try {
    const url = `${API_SESSIONS}?page=1&page_size=15`;
    console.log('loadSessionHistory: 请求URL:', url);

    const res = await fetch(url, {
      headers: { 'Authorization': `Bearer ${authToken}` },
    });

    console.log('loadSessionHistory: 响应状态:', res.status, res.statusText);

    if (!res.ok) {
      console.error('loadSessionHistory: API请求失败:', res.status, res.statusText);
      sessionHistoryList.innerHTML = '<p class="placeholder-text error">加载历史会话失败，请重试</p>';
      return;
    }

    const serverSessions = await res.json();
    console.log('loadSessionHistory: 收到会话数据:', serverSessions);
    renderServerSessionHistory(serverSessions);
  } catch (error) {
    console.error('loadSessionHistory: 网络错误:', error);
    sessionHistoryList.innerHTML = '<p class="placeholder-text error">网络错误，请检查连接</p>';
  }
}

// ===== 渲染服务端历史会话列表 =====
function renderServerSessionHistory(serverSessions) {
  if (!serverSessions || serverSessions.length === 0) {
    sessionHistoryList.innerHTML = '<p class="placeholder-text">暂无历史会话</p>';
    return;
  }
  // 获取当前激活会话的服务端 sessionId
  const activeSession = sessions.get(activeLocalId);
  const activeServerId = activeSession ? activeSession.sessionId : null;

  sessionHistoryList.innerHTML = serverSessions.map(s => {
    const date = new Date(s.create_time).toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric' });
    // 优先用 title，其次用 last_message，最后展示占位符
    const displayTitle = s.title || s.last_message || '（空会话）';
    const preview = s.last_message || '（无消息）';
    const isActive = s.session_id === activeServerId ? ' active' : '';

    return `
      <div class="session-history-item${isActive}" data-sid="${s.session_id}" data-preview="${encodeURIComponent(preview)}" data-title="${encodeURIComponent(displayTitle)}" onclick="switchToServerSession(this)">
        <div class="session-history-preview">${escapeHtml(displayTitle)}</div>
        <div class="session-history-meta">${date} · ${s.message_count} 条消息</div>
      </div>
    `;
  }).join('');
}

// ===== 切换到服务端历史会话 =====
async function switchToServerSession(el) {
  const serverId = el.dataset.sid;
  const preview = decodeURIComponent(el.dataset.preview || '');
  const servTitle = decodeURIComponent(el.dataset.title || '');

  // 检查本地是否已有该会话
  for (const [lid, state] of sessions) {
    if (state.sessionId === serverId) {
      switchToLocalSession(lid);
      return;
    }
  }

  // 本地没有，创建一个新的本地会话条目来承载它
  const lid = _newLocalId();

  // 先显示加载状态
  sessions.set(lid, {
    sessionId: serverId,
    title: servTitle || preview.substring(0, 20),
    messages: `
      <div class="loading-message">
        <div class="loading-icon">⏳</div>
        <h2>正在加载历史记录...</h2>
        <p>请稍候，正在从云端获取聊天记录</p>
      </div>
    `,
    messageCount: 0,
    emotion: null,
    emotionIntensity: null,
    emotionDistribution: null,
    suggestions: [],
    createdAt: Date.now(),
  });

  switchToLocalSession(lid);

  // 禁用输入框，防止用户在加载过程中输入
  setInputDisabled(true, '正在加载历史记录...');

  // 从后端获取历史记录
  await loadSessionHistoryFromServer(serverId, lid, servTitle || preview);
}

// ===== 从服务端加载会话历史记录 =====
async function loadSessionHistoryFromServer(serverId, localId, defaultTitle) {
  if (!authToken) {
    // 未登录用户无法获取历史记录
    console.log('loadSessionHistoryFromServer: 没有认证token，无法获取历史记录');
    updateSessionWithNoHistory(localId, defaultTitle, '请先登录以查看历史记录');
    // 启用输入框
    setInputDisabled(false);
    return;
  }

  try {
    const url = API_SESSION_HISTORY(serverId);
    console.log('loadSessionHistoryFromServer: 请求URL:', url);
    console.log('loadSessionHistoryFromServer: 使用token:', authToken.substring(0, 20) + '...');

    const res = await fetch(url, {
      headers: { 'Authorization': `Bearer ${authToken}` },
    });

    console.log('loadSessionHistoryFromServer: 响应状态:', res.status, res.statusText);

    if (!res.ok) {
      let errorDetail = `HTTP ${res.status}`;
      try {
        const errorData = await res.json();
        errorDetail = errorData.detail || errorData.message || errorDetail;
        console.log('loadSessionHistoryFromServer: 错误详情:', errorDetail);
      } catch (parseError) {
        // 无法解析错误响应体
      }
      console.error('loadSessionHistoryFromServer: API请求失败:', errorDetail);
      throw new Error(errorDetail);
    }

    const data = await res.json();
    console.log('loadSessionHistoryFromServer: 收到历史记录数据:', data);

    // 更新会话状态
    const state = sessions.get(localId);
    if (state) {
      // 渲染历史消息
      state.messages = renderHistoryMessages(data.messages);
      state.messageCount = data.total_count;
      state.title = data.title || (data.messages.length > 0 ? getSessionTitleFromMessages(data.messages) : defaultTitle);

      // 从历史消息中统计情绪分布（取所有用户消息）
      const userMsgs = (data.messages || []).filter(m => m.role === 'user').map(m => m.content);
      if (userMsgs.length > 0) {
        state.emotionDistribution = calcEmotionDistribution(userMsgs);
        // 主导情绪取分布中比例最高的
        const topEmotion = Object.keys(state.emotionDistribution)[0];
        state.emotion = topEmotion || null;
        state.emotionIntensity = null;
      } else {
        // 兜底：从最后一条 AI 消息中提取
        const lastBotMsg = [...(data.messages || [])].reverse().find(m => m.role === 'assistant');
        if (lastBotMsg && lastBotMsg.emotion) {
          state.emotion = lastBotMsg.emotion;
          state.emotionDistribution = { [lastBotMsg.emotion]: 1.0 };
        }
      }

      // 更新UI
      if (activeLocalId === localId) {
        chatMessages.innerHTML = state.messages;
        messageCountEl.textContent = state.messageCount;
        scrollToBottom();
        renderLocalSessionList();
        // 恢复情绪面板
        updateEmotionPanel(state.emotionDistribution);
      }
    }

    // 加载成功，启用输入框
    setInputDisabled(false);

  } catch (error) {
    console.error('loadSessionHistoryFromServer: 加载历史记录失败:', error.message);
    updateSessionWithNoHistory(localId, defaultTitle, `加载失败: ${error.message}`);
    // 加载失败也要启用输入框
    setInputDisabled(false);
  }
}

// ===== 渲染历史消息 =====
function renderHistoryMessages(messages) {
  if (!messages || messages.length === 0) {
    return `
      <div class="welcome-message">
        <div class="welcome-icon">📂</div>
        <h2>历史会话</h2>
        <p>这是一个空的会话记录<br/>开始新的对话吧 💬</p>
      </div>
    `;
  }

  return messages.map(msg => {
    const isUser = msg.role === 'user';
    const time = new Date(msg.create_time).toLocaleTimeString('zh-CN', {
      hour: '2-digit', minute: '2-digit'
    });
    return `
      <div class="message ${msg.role}">
        <div class="message-avatar">${isUser ? '👤' : '🤖'}</div>
        <div class="message-content">
          <div class="message-bubble">${escapeHtml(msg.content)}</div>
          <span class="message-time">${time}</span>
        </div>
      </div>
    `;
  }).join('');
}

// ===== 从消息中提取会话标题 =====
function getSessionTitleFromMessages(messages) {
  // 优先查找第一条用户消息作为标题
  const firstUserMessage = messages.find(msg => msg.role === 'user');
  if (firstUserMessage) {
    return firstUserMessage.content.substring(0, 20) +
      (firstUserMessage.content.length > 20 ? '...' : '');
  }

  // 如果没有用户消息，使用第一条消息
  if (messages.length > 0) {
    return messages[0].content.substring(0, 20) +
      (messages[0].content.length > 20 ? '...' : '');
  }

  return '历史会话';
}

// ===== 更新无历史记录的会话状态 =====
function updateSessionWithNoHistory(localId, defaultTitle, errorMessage = null) {
  const state = sessions.get(localId);
  if (state) {
    let messageContent;
    if (errorMessage) {
      // 显示具体的错误信息
      messageContent = `
        <div class="welcome-message">
          <div class="welcome-icon error">⚠️</div>
          <h2>加载失败</h2>
          <p>${escapeHtml(errorMessage)}<br/>当前会话：${escapeHtml(defaultTitle)}</p>
          <button class="login-btn" onclick="showLoginModal()">重新登录</button>
        </div>
      `;
    } else {
      // 默认的登录提示
      messageContent = `
        <div class="welcome-message">
          <div class="welcome-icon">🔒</div>
          <h2>需要登录</h2>
          <p>请先登录才能查看云端历史会话记录<br/>当前会话：${escapeHtml(defaultTitle)}</p>
          <button class="login-btn" onclick="showLoginModal()">立即登录</button>
        </div>
      `;
    }

    state.messages = messageContent;
    state.title = defaultTitle;

    if (activeLocalId === localId) {
      chatMessages.innerHTML = state.messages;
      renderLocalSessionList();
    }
  }
  
  // 确保输入框被启用
  setInputDisabled(false);
}

// ===== 创建新会话 =====
function createNewSession() {
  // 保存当前会话状态
  _saveCurrentSession();

  const lid = _newLocalId();
  const isLoggedIn = currentUser && !currentUser.user_id.startsWith('guest_');
  const welcomeHtml = `
    <div class="welcome-message">
      <div class="welcome-icon">🌟</div>
      <h2>你好，我是 ForU</h2>
      <p>${isLoggedIn
      ? `欢迎回来，${escapeHtml(currentUser.nickname || currentUser.username)}！<br/>发送消息即可开始新的会话 💙`
      : '我是你的情感陪伴助手，随时倾听你的心声。<br />无论开心、难过还是困惑，都可以和我聊聊 💙'
    }</p>
    </div>
  `;

  sessions.set(lid, {
    sessionId: null,
    title: '新会话',
    messages: welcomeHtml,
    messageCount: 0,
    emotion: null,
    emotionIntensity: null,
    emotionDistribution: null,
    suggestions: [],
    createdAt: Date.now(),
  });

  switchToLocalSession(lid);
}

// ===== 切换到本地会话 =====
function switchToLocalSession(lid) {
  // 保存当前会话状态（如果有）
  if (activeLocalId && activeLocalId !== lid) {
    _saveCurrentSession();
  }

  activeLocalId = lid;
  const state = sessions.get(lid);
  if (!state) return;

  // 恢复聊天区域
  chatMessages.innerHTML = state.messages;
  scrollToBottom();

  // 恢复会话信息
  sessionIdEl.textContent = state.sessionId || '未开始';
  messageCountEl.textContent = state.messageCount;

  // 恢复情绪面板
  updateEmotionPanel(state.emotionDistribution);

  // 恢复建议
  if (state.suggestions && state.suggestions.length > 0) {
    updateSuggestions(state.suggestions);
  } else {
    suggestionsList.innerHTML = '<p class="placeholder-text">开始聊天后，我会给你一些建议 💬</p>';
  }

  // 刷新本地会话列表
  renderLocalSessionList();

  // 刷新服务端历史高亮
  document.querySelectorAll('.session-history-item').forEach(el => {
    el.classList.toggle('active', el.dataset.sid === state.sessionId);
  });

  // 检查是否为加载中的会话，如果是则禁用输入框
  const isLoadingSession = state.messages.includes('loading-message');
  if (isLoadingSession) {
    setInputDisabled(true, '正在加载历史记录...');
  } else {
    setInputDisabled(false);
  }
}

// ===== 保存当前会话状态到 sessions Map =====
function _saveCurrentSession() {
  if (!activeLocalId) return;
  const state = sessions.get(activeLocalId);
  if (!state) return;
  state.messages = chatMessages.innerHTML;
  state.messageCount = parseInt(messageCountEl.textContent) || 0;
}

// ===== 生成本地会话 ID =====
function _newLocalId() {
  return `local_${++localIdCounter}_${Date.now()}`;
}

// ===== 渲染本地会话列表（侧边栏"当前会话"区域） =====
function renderLocalSessionList() {
  if (!localSessionList) return;
  if (sessions.size === 0) {
    localSessionList.innerHTML = '<p class="placeholder-text">暂无会话</p>';
    return;
  }

  // 按创建时间倒序
  const sorted = [...sessions.entries()].sort((a, b) => b[1].createdAt - a[1].createdAt);

  localSessionList.innerHTML = sorted.map(([lid, state]) => {
    const isActive = lid === activeLocalId ? ' active' : '';
    const title = state.title || '新会话';
    const date = new Date(state.createdAt).toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric' });
    const subtext = state.sessionId
      ? `${date}`
      : '尚未发送消息';
    // 已登录且有服务端 sessionId 才显示编辑按钮
    const canEdit = authToken && state.sessionId && !state.sessionId.startsWith('guest_');
    const editBtn = canEdit
      ? `<button class="btn-edit-title" title="修改标题" onclick="event.stopPropagation();startEditTitle('${lid}')">✏️</button>`
      : '';
    return `
      <div class="session-history-item${isActive}" data-lid="${lid}" onclick="switchToLocalSession('${lid}')">
        <div class="session-title-row">
          <span class="session-history-preview">${escapeHtml(title)}</span>
          ${editBtn}
        </div>
        <div class="session-history-meta">${subtext}</div>
      </div>
    `;
  }).join('');
}

// ===== 开始编辑会话标题 =====
function startEditTitle(lid) {
  const state = sessions.get(lid);
  if (!state) return;

  // 找到对应的 DOM 节点
  const itemEl = localSessionList.querySelector(`[data-lid="${lid}"]`);
  if (!itemEl) return;

  const titleRow = itemEl.querySelector('.session-title-row');
  const currentTitle = state.title || '新会话';

  // 替换为输入框
  titleRow.innerHTML = `
    <input class="title-edit-input" id="titleInput_${lid}" type="text"
      value="${escapeHtml(currentTitle)}" maxlength="100"
      onclick="event.stopPropagation()"
      onkeydown="handleTitleKeyDown(event, '${lid}')" />
    <button class="btn-title-confirm" title="保存" onclick="event.stopPropagation();saveEditTitle('${lid}')">✔</button>
    <button class="btn-title-cancel"  title="取消" onclick="event.stopPropagation();cancelEditTitle('${lid}')">✖</button>
  `;

  // 自动聚焦并全选
  const input = document.getElementById(`titleInput_${lid}`);
  if (input) { input.focus(); input.select(); }
}

// ===== 标题输入框键盘事件 =====
function handleTitleKeyDown(e, lid) {
  if (e.key === 'Enter') { e.preventDefault(); saveEditTitle(lid); }
  if (e.key === 'Escape') { e.preventDefault(); cancelEditTitle(lid); }
}

// ===== 保存标题编辑 =====
async function saveEditTitle(lid) {
  const input = document.getElementById(`titleInput_${lid}`);
  if (!input) return;
  const newTitle = input.value.trim();
  if (!newTitle) { showToast('标题不能为空', 'error'); return; }

  const state = sessions.get(lid);
  if (!state) return;

  // 先更新本地
  state.title = newTitle;
  renderLocalSessionList();

  // 如果已登录且有服务端 sessionId，同步到云端
  if (authToken && state.sessionId) {
    await syncTitleToServer(state.sessionId, newTitle);
  }
}

// ===== 取消标题编辑 =====
function cancelEditTitle(lid) {
  renderLocalSessionList();
}

// ===== 同步标题到服务端 =====
async function syncTitleToServer(sessionId, title) {
  try {
    const res = await fetch(API_SESSION_TITLE(sessionId), {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken}`,
      },
      body: JSON.stringify({ title }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      showToast('标题同步失败：' + (err.detail || `HTTP ${res.status}`), 'error');
    }
  } catch (e) {
    showToast('标题同步失败：网络错误', 'error');
  }
}

// ===== 自动调整输入框高度 =====
function autoResize() {
  messageInput.style.height = 'auto';
  messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
}

// ===== 键盘事件 =====
function handleKeyDown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

// ===== 发送消息 =====
async function sendMessage() {
  const text = messageInput.value.trim();
  if (!text || isLoading) return;

  messageInput.value = '';
  messageInput.style.height = 'auto';

  const welcome = chatMessages.querySelector('.welcome-message');
  if (welcome) welcome.remove();

  appendMessage('user', text);

  // 更新当前会话消息数
  const state = sessions.get(activeLocalId);
  if (state) {
    state.messageCount++;
    // 用第一条用户消息作为会话标题
    if (state.title === '新会话') {
      state.title = text.substring(0, 20) + (text.length > 20 ? '...' : '');
    }
    messageCountEl.textContent = state.messageCount;
  }

  const typingEl = showTyping();
  setLoading(true);

  try {
    // 获取当前会话的 sessionId（可能为 null，后端会自动创建）
    const currentSessionId = state ? state.sessionId : null;
    const response = await callChatAPI(text, currentSessionId);
    typingEl.remove();

    appendMessage('bot', response.response, response.emotion, response.emotion_intensity);
    if (state) {
      state.messageCount++;
      messageCountEl.textContent = state.messageCount;
    }

    // 更新服务端返回的 session_id
    if (response.session_id) {
      if (state) {
        state.sessionId = response.session_id;
      }
      sessionIdEl.textContent = response.session_id.substring(0, 8) + '...';
    }


    updateSuggestions(response.suggestions);

    // 更新情绪面板（优先使用后端返回的分布，否则用单条情绪构造）
    const dist = response.emotion_distribution
      || (response.emotion ? { [response.emotion]: 1.0 } : null);
    updateEmotionPanel(dist);

    // 保存情绪状态到当前会话
    if (state) {
      state.emotion = response.emotion;
      state.emotionIntensity = response.emotion_intensity;
      state.emotionDistribution = dist;
      state.suggestions = response.suggestions || [];
    }

    // 刷新本地会话列表（更新标题/消息数）
    renderLocalSessionList();

    // 登录用户刷新服务端历史会话列表
    if (authToken) {
      await loadSessionHistory();
    }
  } catch (err) {
    typingEl.remove();
    showToast('发送失败：' + (err.message || '网络错误，请检查后端服务是否启动'), 'error');
    appendMessage('bot', '抱歉，我暂时无法回复，请稍后再试 😔');
  } finally {
    setLoading(false);
  }
}

// ===== 调用后端接口 =====
async function callChatAPI(message, currentSessionId) {
  const headers = { 'Content-Type': 'application/json' };
  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  }

  const body = {
    message,
    session_id: currentSessionId || null,
    deep_thinking: deepThinkingToggle.checked,
  };

  const res = await fetch(API_CHAT_SIMPLE, {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || `HTTP ${res.status}`);
  }

  return await res.json();
}

// ===== 追加消息气泡 =====
function appendMessage(role, text, emotion, intensity) {
  const isUser = role === 'user';
  const now = new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });

  const msgEl = document.createElement('div');
  msgEl.className = `message ${role}`;

  const avatar = isUser ? '👤' : '🤖';

  msgEl.innerHTML = `
    <div class="message-avatar">${avatar}</div>
    <div class="message-content">
      <div class="message-bubble">${escapeHtml(text)}</div>
      <span class="message-time">${now}</span>
    </div>
  `;

  chatMessages.appendChild(msgEl);
  scrollToBottom();
}

// ===== 显示打字动画 =====
function showTyping() {
  const el = document.createElement('div');
  el.className = 'typing-indicator';
  el.innerHTML = `
    <div class="message-avatar">🤖</div>
    <div class="typing-dots">
      <span></span><span></span><span></span>
    </div>
  `;
  chatMessages.appendChild(el);
  scrollToBottom();
  return el;
}

// ===== 前端情绪分布计算（与后端逻辑一致，用于历史记录） =====
function calcEmotionDistribution(messages) {
  const counts = {};
  for (const text of messages) {
    const lower = text.toLowerCase();
    let bestEmotion = 'neutral';
    let bestScore = 0;
    for (const [emotion, info] of Object.entries(EMOTION_MAP)) {
      // 用情绪label做简单关键词匹配（前端无完整关键词表，用label兜底）
      // 实际分布由后端API返回，此处仅作历史记录的本地估算
      const score = (lower.includes(info.label) ? 1 : 0);
      if (score > bestScore) { bestScore = score; bestEmotion = emotion; }
    }
    counts[bestEmotion] = (counts[bestEmotion] || 0) + 1;
  }
  const total = messages.length;
  const dist = {};
  for (const [e, c] of Object.entries(counts)) dist[e] = Math.round(c / total * 10000) / 10000;
  return Object.fromEntries(Object.entries(dist).sort((a, b) => b[1] - a[1]));
}

// ===== 更新情绪面板（多情绪比例列表） =====
function updateEmotionPanel(distribution) {
  if (!emotionDisplay) return;
  if (!distribution || Object.keys(distribution).length === 0) {
    emotionPlaceholder.style.display = '';
    emotionDisplay.style.display = 'none';
    return;
  }
  // 过滤掉比例为0的，最多展示4种
  const entries = Object.entries(distribution)
    .filter(([, r]) => r > 0)
    .slice(0, 4);

  emotionDisplay.innerHTML = entries.map(([emotion, ratio]) => {
    const info = EMOTION_MAP[emotion] || { icon: '😐', label: emotion, color: '#b2bec3' };
    const pct = Math.round(ratio * 100);
    return `
      <div class="emotion-dist-item">
        <div class="emotion-dist-header">
          <span class="emotion-dist-icon">${info.icon}</span>
          <span class="emotion-dist-label">${info.label}</span>
          <span class="emotion-dist-pct">${pct}%</span>
        </div>
        <div class="emotion-dist-track">
          <div class="emotion-dist-fill" style="width:${pct}%;background:${info.color};"></div>
        </div>
      </div>
    `;
  }).join('');

  emotionPlaceholder.style.display = 'none';
  emotionDisplay.style.display = '';
}

// ===== 更新建议列表 =====
function updateSuggestions(suggestions) {
  if (!suggestions || suggestions.length === 0) return;
  suggestionsList.innerHTML = suggestions
    .map(s => `<div class="suggestion-item">${escapeHtml(s)}</div>`)
    .join('');
}

// ===== 工具函数 =====
function setLoading(loading) {
  isLoading = loading;
  sendBtn.disabled = loading;
  statusDot.className = 'status-dot' + (loading ? ' loading' : '');
  statusText.textContent = loading ? '思考中...' : '就绪';
}

function updateMessageCount() {
  messageCountEl.textContent = messageCount;
}

function scrollToBottom() {
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/\n/g, '<br>');
}

function showToast(msg, type = 'error') {
  const toast = document.createElement('div');
  const colors = { error: '#d63031', success: '#00b894', info: '#636e72' };
  toast.className = 'error-toast';
  toast.style.background = colors[type] || colors.error;
  toast.textContent = msg;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 3500);
}

// ===== 设置输入框禁用状态 =====
function setInputDisabled(disabled, placeholder = '') {
  if (messageInput) {
    messageInput.disabled = disabled;
    messageInput.placeholder = placeholder || '输入消息...';
    
    // 更新发送按钮状态
    if (sendBtn) {
      sendBtn.disabled = disabled || isLoading;
    }
    
    // 添加/移除禁用样式到输入框和父容器
    const inputWrapper = messageInput.closest('.input-wrapper');
    if (inputWrapper) {
      if (disabled) {
        inputWrapper.classList.add('disabled');
        messageInput.classList.add('disabled');
      } else {
        inputWrapper.classList.remove('disabled');
        messageInput.classList.remove('disabled');
      }
    }
  }
}

// ===== 启动 =====
document.addEventListener('DOMContentLoaded', () => {
  init().catch(err => console.error('[ForU] 初始化失败:', err));
});
