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

        // Reset UI
        agentLogs.innerHTML = '';
        motivationBox.style.display = 'none';
        motivationText.textContent = '';
        analysisBox.textContent = '';
        scheduleContainer.innerHTML = '';
        
        consoleSection.style.display = 'block';
        resultsSection.style.display = 'none';
        runBtn.disabled = true;
        runBtn.innerHTML = '<i data-lucide="loader" class="spin"></i> Yapay Zeka Düşünüyor...';
        lucide.createIcons();

        // Connect WebSocket
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/plan`;
        
        let ws;
        try {
             ws = new WebSocket(wsUrl);
        } catch (e) {
             // Fallback to localhost if loaded directly from file
             ws = new WebSocket(`ws://127.0.0.1:8000/ws/plan`);
        }

        ws.onopen = () => {
            console.log("WebSocket connected.");
            ws.send(JSON.stringify({
                api_key: "benim-ozel-api-keyim",
                tasks: tasks,
                energy_level: energy
            }));
            appendLog("Sistem bağlandı. Ajan ağı uyandırılıyor...");
        };

        ws.onmessage = (event) => {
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
                ws.close();
            }
        };

        ws.onclose = () => {
            runBtn.disabled = false;
            runBtn.innerHTML = '<i data-lucide="sparkles"></i> Ajan Ekibini Çalıştır';
            lucide.createIcons();
            appendLog("Bağlantı kapandı.");
        };

        ws.onerror = (err) => {
            console.error("WebSocket Error:", err);
            appendLog("❌ Sunucuya bağlanılamadı. Backend çalışıyor mu?");
            runBtn.disabled = false;
        };
    });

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
            scheduleContainer.innerHTML = '<p>Görev bulunamadı.</p>';
            return;
        }

        tasks.forEach(item => {
            const card = document.createElement('div');
            card.className = 'task-card';
            
            card.innerHTML = `
                <div class="card-header">
                    <span class="time-badge"><i data-lucide="clock"></i> ${item.time}</span>
                    <span class="value-badge">💎 ${item.alignment}</span>
                </div>
                <div class="task-title">${item.task}</div>
                <div class="cog-load"><i data-lucide="zap"></i> Bilişsel Yük: ${item.cognitive_load}/10</div>
            `;
            scheduleContainer.appendChild(card);
        });
        lucide.createIcons();
    }
});
