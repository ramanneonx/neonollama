/**
 * N.E.O.N. Frontend Script
 * Connects the UI to Pywebview Server API / SSE Events
 */

document.addEventListener("DOMContentLoaded", () => {
    // --- Window Controls ---
    document.getElementById('btn-minimize').addEventListener('click', () => {
        if(window.pywebview) pywebview.api.minimize_window();
    });
    
    document.getElementById('btn-close').addEventListener('click', () => {
        if(window.pywebview) pywebview.api.close_window();
    });

    const cmdInput = document.getElementById('cmd-input');
    const btnSend = document.getElementById('btn-send');
    const btnMic = document.getElementById('btn-mic');
    
    cmdInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && cmdInput.value.trim() !== '') {
            sendCommand(cmdInput.value.trim());
            cmdInput.value = '';
        }
    });
    
    btnSend.addEventListener('click', () => {
        if (cmdInput.value.trim() !== '') {
            sendCommand(cmdInput.value.trim());
            cmdInput.value = '';
        }
    });

    if(btnMic) {
        btnMic.addEventListener('click', () => {
            setOrbState('listening');
            if(window.pywebview && window.pywebview.api && window.pywebview.api.start_voice_input) {
                window.pywebview.api.start_voice_input().then(text => {
                    handleVoiceResult(text);
                });
            } else {
                fetch('/voice', { method: 'POST' })
                    .then(r => r.json())
                    .then(res => {
                        if(res.response) {
                            handleResponse({text: res.response});
                        } else if (res.error) {
                            appendMessage("Voice Error: " + res.error, 'sys-msg');
                            setOrbState('idle');
                        } else {
                            setOrbState('idle');
                        }
                    })
                    .catch(err => {
                        appendMessage("Voice link offline.", 'sys-msg');
                        setOrbState('idle');
                    });
            }
        });
    }

    function handleVoiceResult(text) {
        if(text) {
            cmdInput.value = text;
            sendCommand(text);
        } else {
            setOrbState('idle');
            appendMessage("Didn't catch that. Try again.", 'sys-msg');
        }
    }

    // --- Event Stream (SSE) Integration ---
    setupEventStream();
    
    // --- Initial System Info Poll ---
    setInterval(updateStats, 2000);
});

function sendCommand(cmdText) {
    appendMessage(cmdText, 'user-msg');
    
    if(window.pywebview && window.pywebview.api) {
        // Change orb to thinking
        setOrbState('thinking');
        window.pywebview.api.submit_command(cmdText).then(response => {
            handleResponse(response);
        }).catch(err => {
            appendMessage("System link offline. Command failed.", 'neon-msg warn-text');
            setOrbState('idle');
        });
    } else {
        // Fallback for browser testing
        setTimeout(() => {
            handleResponse({text: `[Offline Mode] Received: ${cmdText}`, action: null});
        }, 800);
    }
}

function handleResponse(response) {
    setOrbState('idle');
    if (!response) return;
    
    let html = `<div class="msg-content">${response.text}</div>`;
    
    if (response.action) {
        html += `<div class="action-badge">⚡ ${response.action}</div>`;
    }
    
    appendMessage(html, 'neon-msg', true);
}

function appendMessage(content, typeClass, isHtml=false) {
    const history = document.getElementById('chat-history');
    
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${typeClass}`;
    
    if (isHtml) {
        msgDiv.innerHTML = content;
    } else {
        const textDiv = document.createElement('div');
        textDiv.className = 'msg-content';
        textDiv.textContent = content;
        msgDiv.appendChild(textDiv);
    }
    
    history.appendChild(msgDiv);
    history.scrollTop = history.scrollHeight;
}

function appendContext(text, type='sys-entry') {
    const stream = document.getElementById('context-stream');
    const entry = document.createElement('div');
    entry.className = `context-entry ${type}`;
    
    const time = new Date().toLocaleTimeString('en-US', { hour12: false, hour: "numeric", minute: "numeric", second: "numeric" });
    entry.innerHTML = `<span style="opacity:0.5">[${time}]</span> ${text}`;
    
    stream.prepend(entry);
    
    // Keep max 20 entries
    if(stream.children.length > 20) {
        stream.removeChild(stream.lastChild);
    }
}

function updateStats() {
    if(window.pywebview && window.pywebview.api) {
        window.pywebview.api.get_system_stats().then(stats => {
            if(stats) {
                document.getElementById('stat-cpu').textContent = `${stats.cpu}%`;
                document.getElementById('stat-ram').textContent = `${stats.ram}%`;
            }
        });
    } else {
        // Mock stats
        document.getElementById('stat-cpu').textContent = `${Math.floor(Math.random() * 20 + 10)}%`;
        document.getElementById('stat-ram').textContent = `${Math.floor(Math.random() * 40 + 40)}%`;
    }
}

function setupEventStream() {
    const evtSource = new EventSource("/events");

    evtSource.onmessage = function(event) {
        try {
            const data = JSON.parse(event.data);
            
            if(data.type === 'response') {
                handleResponse({text: data.content});
            }
            else if(data.type === 'state_change') {
                setOrbState(data.state);
            }
            else if(data.type === 'context_update') {
                appendContext(data.content, data.level || 'sys-entry');
            }
            else if(data.type === 'focus_sync') {
                updateFocusUI(data);
            }
            else if(data.type === 'focus_alarm') {
                handleFocusAlarm(data);
            }
        } catch(e) {
            console.error("SSE parse error", e);
        }
    };

    evtSource.onerror = function() {
        console.log("SSE Connection lost. Retrying in 5s...");
        evtSource.close();
        setTimeout(setupEventStream, 5000);
    };
}

// --- Focus Timer Logic ---
const activeTimersUI = {};

function startFocusTimer(preset, seconds) {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.start_focus_timer(preset, seconds).then(res => {
            appendContext(`Focus session started: ${res.name}`, 'success-entry');
        });
    } else {
        // Mock for browser
        fetch(`/focus/start?preset=${preset}&seconds=${seconds}`, {method: 'POST'})
            .then(r => r.json())
            .then(res => appendContext(`[Browser] Started ${res.name}`, 'success-entry'));
    }
}

function stopFocusTimer(preset) {
    if (window.pywebview && window.pywebview.api) {
        window.pywebview.api.stop_focus_timer(preset);
    } else {
        fetch(`/focus/stop?preset=${preset}`, {method: 'POST'});
    }
}

function updateFocusUI(data) {
    const container = document.getElementById('focus-timers');
    const noTimers = container.querySelector('.no-timers');
    if (noTimers) noTimers.remove();

    let timerEl = document.getElementById(`timer-${data.id}`);
    if (!timerEl) {
        timerEl = document.createElement('div');
        timerEl.id = `timer-${data.id}`;
        timerEl.className = 'timer-bar';
        container.appendChild(timerEl);
    }

    const mins = Math.floor(data.remaining / 60);
    const secs = String(data.remaining % 60).padStart(2, '0');

    timerEl.innerHTML = `
        <div class="timer-info">
            <span class="timer-name">${data.name}</span>
            <span class="timer-countdown">${mins}:${secs}</span>
        </div>
        <button class="stop-timer-btn" onclick="stopFocusTimer('${data.id}')">STOP</button>
    `;
    
    activeTimersUI[data.id] = Date.now();
    cleanStaleTimers();
}

function handleFocusAlarm(data) {
    appendContext(data.content, 'warn-entry');
    appendMessage(`🔔 <strong>FOCUS ALERT:</strong> ${data.content}`, 'neon-msg warn-text', true);
    
    const el = document.getElementById(`timer-${data.id}`);
    if (el) el.remove();
    
    if (document.getElementById('focus-timers').children.length === 0) {
        document.getElementById('focus-timers').innerHTML = '<div class="no-timers">No active focus timers.</div>';
    }
}

function cleanStaleTimers() {
    // If a timer hasn't been synced in 5 seconds, remove it
    const now = Date.now();
    for (const id in activeTimersUI) {
        if (now - activeTimersUI[id] > 5000) {
            const el = document.getElementById(`timer-${id}`);
            if (el) el.remove();
            delete activeTimersUI[id];
        }
    }
}

// Ensure the functions exist globally to be called from Pywebview
window.sendCommand = sendCommand;
window.setOrbState = setOrbState;
window.startFocusTimer = startFocusTimer;
window.stopFocusTimer = stopFocusTimer;
