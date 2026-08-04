document.addEventListener('DOMContentLoaded', () => {
    const slider = document.getElementById('energy-slider');
    const energyVal = document.getElementById('energy-val');
    const tasksInput = document.getElementById('tasks-input');
    const runBtn = document.getElementById('run-agents-btn');
    
    const consoleSection = document.getElementById('console-section');
    const agentLogs = document.getElementById('agent-logs');
    const motivationBox = document.getElementById('motivation-box');
    const motivationText = document.getElementById('motivation-text');
    
    const resultsSection = document.getElementById('results-section');
    const analysisBox = document.getElementById('analysis-box');
    const scheduleContainer = document.getElementById('schedule-container');

    // Enerji slider güncelleme
    slider.addEventListener('input', (e) => {
        energyVal.textContent = e.target.value;
    });

    runBtn.addEventListener('click', () => {
        const tasks = tasksInput.value.trim();
        const energy = parseInt(slider.value);

        if (!tasks) {
            alert("Lütfen planlanacak görevleri girin.");
            return;
        }

        // UI sıfırla
        agentLogs.innerHTML = '';
        motivationBox.style.display = 'none';
        motivationText.textContent = '';
        analysisBox.textContent = '';
        scheduleContainer.innerHTML = '';
        
        consoleSection.style.display = 'block';
        resultsSection.style.display = 'none';
        runBtn.disabled = true;
        runBtn.innerHTML = '<i data-lucide="loader" class="spin"></i> Yapay Zeka Düşünüyor...';
        if (typeof lucide !== 'undefined') lucide.createIcons();

        // WebSocket bağlantısı
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host || '127.0.0.1:8000';
        const wsUrl = `${protocol}//${host}/ws/plan`;
        
        let ws;
        try {
            ws = new WebSocket(wsUrl);
        } catch (e) {
            console.error("WebSocket oluşturulamadı:", e);
            appendLog("❌ WebSocket bağlantısı oluşturulamadı. Backend çalışıyor mu?");
            resetButton();
            return;
        }

        ws.onopen = () => {
            console.log("WebSocket bağlandı.");
            ws.send(JSON.stringify({
                api_key: "benim-ozel-api-keyim",
                tasks: tasks,
                energy_level: energy
            }));
            appendLog("🔌 Sistem bağlandı. Ajan ağı uyandırılıyor...");
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                
                if (data.type === 'log') {
                    appendLog(data.message);
                } 
                else if (data.type === 'motivation') {
                    motivationBox.style.display = 'block';
                    typeWriter(motivationText, data.message);
                }
                else if (data.type === 'analysis') {
                    analysisBox.textContent = data.message;
                }
                else if (data.type === 'schedule') {
                    resultsSection.style.display = 'block';
                    renderSchedule(data.data);
                }
                else if (data.type === 'error') {
                    appendLog("❌ HATA: " + data.message);
                }
                else if (data.type === 'done') {
                    appendLog("✅ İşlem tamamlandı!");
                    ws.close();
                }
            } catch (parseErr) {
                console.error("Mesaj parse hatası:", parseErr);
            }
        };

        ws.onclose = () => {
            resetButton();
        };

        ws.onerror = (err) => {
            console.error("WebSocket Hatası:", err);
            appendLog("❌ Sunucuya bağlanılamadı. Backend'in çalıştığından emin olun.");
            appendLog("💡 İpucu: 'python backend.py' komutu ile sunucuyu başlatın.");
            resetButton();
        };
    });

    function resetButton() {
        runBtn.disabled = false;
        runBtn.innerHTML = '<i data-lucide="sparkles"></i> Ajan Ekibini Çalıştır';
        if (typeof lucide !== 'undefined') lucide.createIcons();
    }

    function appendLog(message) {
        const div = document.createElement('div');
        div.className = 'log-entry';
        div.textContent = `> ${message}`;
        agentLogs.appendChild(div);
        agentLogs.scrollTop = agentLogs.scrollHeight;
    }

    function typeWriter(element, text, i = 0) {
        if (i === 0) element.textContent = '';
        if (i < text.length) {
            element.textContent += text.charAt(i);
            setTimeout(() => typeWriter(element, text, i + 1), 20);
        }
    }

    function renderSchedule(tasks) {
        scheduleContainer.innerHTML = '';
        if (!tasks || tasks.length === 0) {
            scheduleContainer.innerHTML = '<p style="color: var(--text-muted);">Görev bulunamadı.</p>';
            return;
        }

        tasks.forEach(item => {
            const card = document.createElement('div');
            card.className = 'task-card';
            
            const cogLoad = item.cognitive_load || 0;
            const cogColor = cogLoad >= 7 ? '#FF4444' : cogLoad >= 4 ? '#FFD700' : '#4AF626';
            
            card.innerHTML = `
                <div class="card-header">
                    <span class="time-badge"><i data-lucide="clock"></i> ${item.time || '--:--'}</span>
                    <span class="value-badge">💎 ${item.alignment || 'Genel'}</span>
                </div>
                <div class="task-title">${item.task || 'Görev'}</div>
                <div class="cog-load" style="color: ${cogColor};">
                    <i data-lucide="zap"></i> Bilişsel Yük: ${cogLoad}/10
                </div>
            `;
            scheduleContainer.appendChild(card);
        });
        if (typeof lucide !== 'undefined') lucide.createIcons();
    }
});
