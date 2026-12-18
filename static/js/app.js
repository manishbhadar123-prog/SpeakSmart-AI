/**
 * SpeakSmart AI Pro - Frontend Controller
 * Manages 4-tab workspace, Web Speech recognition, Web Audio live waveform,
 * SpeechSynthesis TTS, safe DOM annotation rendering, Mock Interviewer,
 * Vocabulary Lab, SQLite Analytics, and accessible native <dialog> modals.
 */

document.addEventListener('DOMContentLoaded', () => {
    // -------------------------------------------------------------------------
    // 1. HELPER UTILITIES & ACCESSIBILITY
    // -------------------------------------------------------------------------
    const liveAnnouncer = document.getElementById('live-announcer');
    function announce(message) {
        if (liveAnnouncer) {
            liveAnnouncer.textContent = message;
        }
    }

    function el(tag, className = '', text = '') {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text) node.textContent = text;
        return node;
    }

    function getStudentName() {
        const input = document.getElementById('student-name-input');
        return input && input.value.trim() ? input.value.trim() : 'Candidate';
    }

    function getGeminiKey() {
        return sessionStorage.getItem('speaksmart_gemini_key') || '';
    }

    // Light-dismiss fallback for browsers without <dialog closedby="any">
    if (!('closedBy' in HTMLDialogElement.prototype)) {
        const outside = (e, dialog) => {
            const r = dialog.getBoundingClientRect();
            return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
        };
        for (const dialog of document.querySelectorAll('dialog[closedby="any"]')) {
            let pressedOutside = false;
            dialog.addEventListener('pointerdown', (e) => {
                pressedOutside = outside(e, dialog);
            });
            dialog.addEventListener('pointerup', (e) => {
                if (pressedOutside && outside(e, dialog)) dialog.close();
            });
        }
    }

    // -------------------------------------------------------------------------
    // 2. TAB NAVIGATION (ARIA Tablist + Keyboard Arrows)
    // -------------------------------------------------------------------------
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));

    function activateTab(tab) {
        tabs.forEach((t) => {
            const selected = t === tab;
            t.setAttribute('aria-selected', String(selected));
            t.tabIndex = selected ? 0 : -1;
        });
        const targetId = tab.getAttribute('aria-controls');
        panels.forEach((p) => {
            p.hidden = p.id !== targetId;
        });

        if (targetId === 'panel-vocab' && !vocabLoaded) {
            loadVocabLab();
        } else if (targetId === 'panel-analytics') {
            loadAnalyticsAndHistory();
        }
    }

    tabs.forEach((tab, idx) => {
        tab.addEventListener('click', () => activateTab(tab));
        tab.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowRight') {
                e.preventDefault();
                const next = tabs[(idx + 1) % tabs.length];
                next.focus();
                activateTab(next);
            } else if (e.key === 'ArrowLeft') {
                e.preventDefault();
                const prev = tabs[(idx - 1 + tabs.length) % tabs.length];
                prev.focus();
                activateTab(prev);
            }
        });
    });

    // -------------------------------------------------------------------------
    // 3. SPEECH SYNTHESIS (TTS) & SETTINGS DIALOG
    // -------------------------------------------------------------------------
    const settingsDialog = document.getElementById('settings-dialog');
    const openSettingsBtn = document.getElementById('open-settings-btn');
    const geminiKeyInput = document.getElementById('gemini-key-input');
    const ttsVoiceSelect = document.getElementById('tts-voice-select');
    const saveSettingsBtn = document.getElementById('save-settings-btn');
    const clearGeminiKeyBtn = document.getElementById('clear-gemini-key-btn');

    let availableVoices = [];

    function populateVoices() {
        if (!('speechSynthesis' in window)) return;
        availableVoices = window.speechSynthesis
            .getVoices()
            .filter((v) => v.lang.toLowerCase().startsWith('en'));

        const savedVoice = sessionStorage.getItem('speaksmart_tts_voice') || '';
        ttsVoiceSelect.replaceChildren();
        ttsVoiceSelect.appendChild(el('option', '', 'Default System English Voice'));

        availableVoices.forEach((voice) => {
            const opt = el('option', '', `${voice.name} (${voice.lang})`);
            opt.value = voice.name;
            if (voice.name === savedVoice) opt.selected = true;
            ttsVoiceSelect.appendChild(opt);
        });
    }

    if ('speechSynthesis' in window) {
        populateVoices();
        window.speechSynthesis.onvoiceschanged = populateVoices;
    }

    function speakText(text, rate = 1.0) {
        if (!('speechSynthesis' in window) || !text) return;
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = 'en-US';
        utterance.rate = rate;
        const selectedName = ttsVoiceSelect.value || sessionStorage.getItem('speaksmart_tts_voice');
        const matched = availableVoices.find((v) => v.name === selectedName);
        if (matched) utterance.voice = matched;
        window.speechSynthesis.speak(utterance);
    }

    openSettingsBtn.addEventListener('click', () => {
        geminiKeyInput.value = getGeminiKey();
        settingsDialog.showModal();
    });

    saveSettingsBtn.addEventListener('click', () => {
        const key = geminiKeyInput.value.trim();
        if (key) {
            sessionStorage.setItem('speaksmart_gemini_key', key);
        } else {
            sessionStorage.removeItem('speaksmart_gemini_key');
        }
        sessionStorage.setItem('speaksmart_tts_voice', ttsVoiceSelect.value);
        settingsDialog.close();
        announce('Settings saved.');
    });

    clearGeminiKeyBtn.addEventListener('click', () => {
        geminiKeyInput.value = '';
        sessionStorage.removeItem('speaksmart_gemini_key');
        settingsDialog.close();
        announce('Switched to 100% offline local mode.');
    });

    // -------------------------------------------------------------------------
    // 4. WEB AUDIO LIVE WAVEFORM VISUALIZER
    // -------------------------------------------------------------------------
    const waveformCanvas = document.getElementById('audio-waveform');
    let audioContext = null;
    let audioStream = null;
    let analyserNode = null;
    let waveformFrameId = null;

    function drawIdleWaveform() {
        if (!waveformCanvas) return;
        const ctx = waveformCanvas.getContext('2d');
        ctx.clearRect(0, 0, waveformCanvas.width, waveformCanvas.height);
        ctx.strokeStyle = 'rgba(99, 102, 241, 0.35)';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(0, waveformCanvas.height / 2);
        ctx.lineTo(waveformCanvas.width, waveformCanvas.height / 2);
        ctx.stroke();
    }
    drawIdleWaveform();

    async function startWaveform() {
        if (!waveformCanvas || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return;
        try {
            audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            audioContext = new AudioCtx();
            const source = audioContext.createMediaStreamSource(audioStream);
            analyserNode = audioContext.createAnalyser();
            analyserNode.fftSize = 64;
            source.connect(analyserNode);

            const bufferLength = analyserNode.frequencyBinCount;
            const dataArray = new Uint8Array(bufferLength);
            const ctx = waveformCanvas.getContext('2d');

            const renderFrame = () => {
                waveformFrameId = requestAnimationFrame(renderFrame);
                analyserNode.getByteFrequencyData(dataArray);
                ctx.clearRect(0, 0, waveformCanvas.width, waveformCanvas.height);

                const barWidth = (waveformCanvas.width / bufferLength) * 1.4;
                let x = 0;
                for (let i = 0; i < bufferLength; i++) {
                    const barHeight = (dataArray[i] / 255) * (waveformCanvas.height - 4);
                    ctx.fillStyle = `rgb(${120 + i * 4}, ${130}, 248)`;
                    ctx.fillRect(x, waveformCanvas.height - barHeight - 2, Math.max(2, barWidth - 2), Math.max(2, barHeight));
                    x += barWidth;
                }
            };
            renderFrame();
        } catch (err) {
            console.warn('Audio waveform visualizer unavailable:', err);
        }
    }

    function stopWaveform() {
        if (waveformFrameId) cancelAnimationFrame(waveformFrameId);
        waveformFrameId = null;
        if (audioStream) {
            audioStream.getTracks().forEach((t) => t.stop());
            audioStream = null;
        }
        if (audioContext && audioContext.state !== 'closed') {
            audioContext.close().catch(() => {});
            audioContext = null;
        }
        drawIdleWaveform();
    }

    // -------------------------------------------------------------------------
    // 5. TAB 1: SPEECH & GRAMMAR STUDIO
    // -------------------------------------------------------------------------
    const textInput = document.getElementById('text-input');
    const analyzeBtn = document.getElementById('analyze-btn');
    const clearBtn = document.getElementById('clear-btn');
    const loadSampleBtn = document.getElementById('load-sample-btn');
    const micBtn = document.getElementById('mic-btn');
    const micStatus = document.getElementById('mic-status');
    const recordingTimer = document.getElementById('recording-timer');
    const resultsSection = document.getElementById('results-section');
    const emptyState = document.getElementById('empty-state');
    const scenarioSelector = document.getElementById('scenario-selector');
    const scenarioPromptText = document.getElementById('scenario-prompt-text');
    const scenarioTipsText = document.getElementById('scenario-tips-text');

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    let isRecording = false;
    let recognition = null;
    let recordingStartTime = null;
    let recordingDuration = 0;
    let timerInterval = null;
    let currentEvaluationData = null;
    let performanceChart = null;

    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = 'en-US';

        recognition.onstart = () => {
            isRecording = true;
            recordingStartTime = Date.now();
            micBtn.classList.add('bg-rose-600', 'recording-pulse');
            micBtn.classList.remove('bg-indigo-600');
            micStatus.textContent = 'Listening... Speak clearly into your mic';
            micStatus.classList.add('text-rose-400');
            recordingTimer.classList.remove('hidden');
            startWaveform();

            timerInterval = setInterval(() => {
                const elapsedSec = Math.floor((Date.now() - recordingStartTime) / 1000);
                recordingDuration = elapsedSec;
                const mins = String(Math.floor(elapsedSec / 60)).padStart(2, '0');
                const secs = String(elapsedSec % 60).padStart(2, '0');
                recordingTimer.textContent = `${mins}:${secs}`;
            }, 1000);
        };

        recognition.onresult = (event) => {
            let transcript = '';
            for (let i = 0; i < event.results.length; i++) {
                transcript += event.results[i][0].transcript;
            }
            textInput.value = transcript;
        };

        recognition.onerror = (event) => {
            stopRecording();
            micStatus.textContent = `Mic status: ${event.error}. You can also type directly.`;
        };

        recognition.onend = () => stopRecording();
    } else {
        micBtn.disabled = true;
        micStatus.textContent = 'Voice speech-to-text requires Chrome or Edge. Type your text below anytime.';
    }

    micBtn.addEventListener('click', () => {
        if (!recognition) return;
        if (isRecording) {
            recognition.stop();
            stopRecording();
        } else {
            try {
                recognition.start();
            } catch (err) {
                console.error(err);
            }
        }
    });

    function stopRecording() {
        if (!isRecording) return;
        isRecording = false;
        clearInterval(timerInterval);
        stopWaveform();
        micBtn.classList.remove('bg-rose-600', 'recording-pulse');
        micBtn.classList.add('bg-indigo-600');
        micStatus.textContent = 'Click mic to speak, or type/paste your speech below';
        micStatus.classList.remove('text-rose-400');
    }

    scenarioSelector.addEventListener('change', () => {
        const opt = scenarioSelector.options[scenarioSelector.selectedIndex];
        scenarioPromptText.textContent = opt.getAttribute('data-prompt') || '';
        scenarioTipsText.textContent = `Examiner Tip: ${opt.getAttribute('data-tips') || ''}`;
    });

    loadSampleBtn.addEventListener('click', () => {
        textInput.value =
            "Um, hello everyone, myself Alex. Actually, i am very happy to discuss about our final year software project, which was built by our team to help students. Maybe it is, like, a very good solution because he do not have to revert back to old manual checking.";
        recordingDuration = 22;
        announce('Sample speech loaded into text area.');
    });

    clearBtn.addEventListener('click', () => {
        textInput.value = '';
        recordingDuration = 0;
        recordingTimer.classList.add('hidden');
        recordingTimer.textContent = '00:00';
        resultsSection.classList.add('hidden');
        emptyState.classList.remove('hidden');
    });

    analyzeBtn.addEventListener('click', async () => {
        const text = textInput.value.trim();
        if (!text) {
            alert('Please enter or record some speech before analyzing.');
            return;
        }

        if (isRecording && recognition) {
            recognition.stop();
            stopRecording();
        }

        const selectedScenario = scenarioSelector.options[scenarioSelector.selectedIndex].text;
        analyzeBtn.disabled = true;
        const originalLabel = analyzeBtn.textContent;
        analyzeBtn.textContent = 'Analyzing...';

        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    text,
                    duration_seconds: recordingDuration > 0 ? recordingDuration : null,
                    scenario: selectedScenario,
                    student_name: getStudentName(),
                    gemini_api_key: getGeminiKey()
                })
            });

            const result = await response.json();
            if (result.status === 'success') {
                currentEvaluationData = result.data;
                renderStudioResults(result.data);
                announce(`Analysis complete. Overall score ${result.data.overall_score} out of 100.`);
            } else {
                alert(result.message || 'An error occurred during evaluation.');
            }
        } catch (error) {
            console.error(error);
            alert('Failed to communicate with the Flask server.');
        } finally {
            analyzeBtn.disabled = false;
            analyzeBtn.replaceChildren(el('i', 'fas fa-wand-magic-sparkles'), el('span', '', 'Analyze Communication'));
        }
    });

    function renderAnnotatedTranscriptSafe(container, segments) {
        container.replaceChildren();
        const styleMap = {
            filler: 'bg-amber-400/20 text-amber-200 border-b-2 border-amber-400 font-medium px-1 rounded',
            grammar: 'bg-rose-400/20 text-rose-200 border-b-2 border-rose-400 font-medium px-1 rounded',
            vocab: 'bg-emerald-400/20 text-emerald-200 border-b-2 border-emerald-400 font-medium px-1 rounded'
        };

        segments.forEach((seg) => {
            if (seg.type === 'plain') {
                container.appendChild(document.createTextNode(seg.text));
            } else {
                const span = el('span', styleMap[seg.type] || '', seg.text);
                if (seg.tooltip) span.setAttribute('aria-label', `${seg.text} (${seg.tooltip})`);
                span.title = seg.tooltip || '';
                container.appendChild(span);
            }
        });
    }

    function renderStudioResults(data) {
        emptyState.classList.add('hidden');
        resultsSection.classList.remove('hidden');

        document.getElementById('overall-score-display').textContent = data.overall_score;
        document.getElementById('grade-badge').textContent = `Grade ${data.grade}`;
        document.getElementById('confidence-badge').textContent = data.confidence.label;
        document.getElementById('confidence-score-text').textContent = `${data.confidence.score}/100`;
        document.getElementById('level-badge').textContent = data.level;
        document.getElementById('tone-feedback').textContent = `Tone: ${data.tone}`;

        document.getElementById('score-grammar').textContent = `${data.scores.grammar}/100`;
        document.getElementById('score-vocab').textContent = `${data.scores.vocabulary}/100`;
        document.getElementById('score-fillers').textContent = `${data.scores.filler_control}/100`;
        document.getElementById('score-fluency').textContent = `${data.scores.fluency}/100`;

        document.getElementById('metric-word-count').textContent = data.metrics.word_count;
        document.getElementById('metric-fillers-count').textContent = `${data.metrics.total_fillers} (${data.metrics.filler_ratio}%)`;
        document.getElementById('metric-readability').textContent = data.metrics.readability;
        document.getElementById('metric-wpm').textContent = data.metrics.wpm ? `${data.metrics.wpm} WPM` : 'N/A';
        document.getElementById('metric-pace-status').textContent = data.metrics.pace_status;

        // Safe DOM Transcript + Pro Rewrite
        renderAnnotatedTranscriptSafe(document.getElementById('annotated-transcript'), data.annotated_segments || []);
        document.getElementById('pro-rewrite-text').textContent = data.rewritten_text || '';
        document.getElementById('rewrite-source-badge').textContent = data.rewrite_source || 'Local NLP Polisher';

        // Fillers List
        const fillersList = document.getElementById('fillers-list');
        fillersList.replaceChildren();
        const fillerCounts = data.fillers.filler_counts;
        const fillerKeys = Object.keys(fillerCounts);
        if (fillerKeys.length === 0) {
            fillersList.appendChild(el('span', 'text-emerald-400 text-xs font-medium', 'No filler words detected!'));
        } else {
            fillerKeys.forEach((k) => {
                const badge = el('span', 'inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-300 border border-amber-500/30');
                badge.appendChild(document.createTextNode(`"${k}" `));
                badge.appendChild(el('span', 'ml-1.5 px-1.5 py-0.5 rounded-full bg-amber-500/40 text-white font-mono', `${fillerCounts[k]}x`));
                fillersList.appendChild(badge);
            });
        }

        // Hedges & Assertiveness
        const hedgesBox = document.getElementById('hedges-box');
        const hedgesDetail = document.getElementById('hedges-detail');
        const hedges = data.confidence.hedges_found || [];
        const assertive = data.confidence.assertive_words_found || [];
        if (hedges.length > 0 || assertive.length > 0) {
            hedgesBox.classList.remove('hidden');
            const hText = hedges.length ? `Hedging phrases: ${hedges.join(', ')}. ` : 'No weak hedging found. ';
            const aText = assertive.length ? `Strong action verbs: ${assertive.join(', ')}.` : '';
            hedgesDetail.textContent = hText + aText;
        } else {
            hedgesBox.classList.add('hidden');
        }

        // Grammar Issues + Passive Voice
        const passiveBadge = document.getElementById('passive-count-badge');
        passiveBadge.textContent = data.grammar.passive_count > 0 ? `${data.grammar.passive_count} passive` : '';

        const grammarList = document.getElementById('grammar-issues-list');
        grammarList.replaceChildren();
        if (data.grammar.issues.length === 0 && data.grammar.passive_count === 0) {
            grammarList.appendChild(el('p', 'text-emerald-400 text-xs font-medium', 'No grammatical errors found. Excellent structure!'));
        } else {
            data.grammar.issues.forEach((g) => {
                const card = el('div', 'p-3 bg-slate-900/60 rounded-lg border border-rose-500/20 text-xs');
                const header = el('div', 'flex items-center justify-between mb-1');
                header.appendChild(el('span', 'font-bold uppercase tracking-wider text-rose-400', g.category));
                header.appendChild(el('span', 'text-slate-400 font-mono', `Found: "${g.matched}"`));
                card.appendChild(header);

                const rec = el('p', 'text-slate-200 mb-1');
                rec.appendChild(document.createTextNode('Try: '));
                rec.appendChild(el('span', 'font-semibold text-emerald-400', `"${g.replacement}"`));
                card.appendChild(rec);
                card.appendChild(el('p', 'text-slate-400', g.explanation));
                grammarList.appendChild(card);
            });

            (data.grammar.passive_voice || []).forEach((pv) => {
                const card = el('div', 'p-3 bg-slate-900/60 rounded-lg border border-amber-500/20 text-xs');
                card.appendChild(el('span', 'font-bold uppercase text-amber-300 block mb-1', 'Style: Passive Voice'));
                card.appendChild(el('p', 'text-slate-300', `Detected "${pv.phrase}". Consider using active voice for stronger impact.`));
                grammarList.appendChild(card);
            });
        }

        // Vocabulary Upgrades
        const vocabList = document.getElementById('vocab-upgrades-list');
        vocabList.replaceChildren();
        if (data.vocabulary.suggestions.length === 0) {
            vocabList.appendChild(el('p', 'text-emerald-400 text-xs font-medium', 'Diverse and rich vocabulary used throughout.'));
        } else {
            data.vocabulary.suggestions.forEach((v) => {
                const card = el('div', 'p-3 bg-slate-900/60 rounded-lg border border-emerald-500/20 text-xs');
                const top = el('div', 'flex items-center justify-between mb-1');
                top.appendChild(el('span', 'text-slate-300', `Basic: "${v.original}"`));
                top.appendChild(el('span', 'text-emerald-400 font-semibold', 'Upgrades'));
                card.appendChild(top);

                const row = el('div', 'flex flex-wrap gap-1.5 mt-1');
                v.suggestions.forEach((s) => {
                    row.appendChild(el('span', 'px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 font-semibold', s));
                });
                card.appendChild(row);
                vocabList.appendChild(card);
            });
        }

        // Recommendations
        const recList = document.getElementById('recommendations-list');
        recList.replaceChildren();
        data.recommendations.forEach((r) => {
            const li = el('li', 'flex items-start text-xs text-slate-300 gap-2');
            li.appendChild(el('i', 'fas fa-circle-arrow-right text-indigo-400 mt-0.5 shrink-0'));
            li.appendChild(el('span', '', r));
            recList.appendChild(li);
        });

        renderRadarChart(data.scores, data.confidence.score);
        resultsSection.scrollIntoView({ behavior: 'smooth' });
    }

    document.getElementById('listen-rewrite-btn').addEventListener('click', () => {
        if (currentEvaluationData && currentEvaluationData.rewritten_text) {
            speakText(currentEvaluationData.rewritten_text, 0.98);
        }
    });

    document.getElementById('copy-rewrite-btn').addEventListener('click', async () => {
        if (!currentEvaluationData || !currentEvaluationData.rewritten_text) return;
        try {
            await navigator.clipboard.writeText(currentEvaluationData.rewritten_text);
            announce('Executive rewrite copied to clipboard.');
        } catch (err) {
            console.warn('Clipboard copy failed:', err);
        }
    });

    function renderRadarChart(scores, confidenceScore) {
        const ctx = document.getElementById('performance-radar-chart');
        if (!ctx) return;
        if (performanceChart) performanceChart.destroy();

        performanceChart = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: ['Grammar', 'Vocabulary', 'Filler Control', 'Fluency', 'Confidence'],
                datasets: [{
                    label: 'Score',
                    data: [scores.grammar, scores.vocabulary, scores.filler_control, scores.fluency, confidenceScore],
                    fill: true,
                    backgroundColor: 'rgba(99, 102, 241, 0.25)',
                    borderColor: 'rgb(99, 102, 241)',
                    pointBackgroundColor: 'rgb(129, 140, 248)',
                    pointBorderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    r: {
                        angleLines: { color: 'rgba(255, 255, 255, 0.1)' },
                        grid: { color: 'rgba(255, 255, 255, 0.08)' },
                        pointLabels: { color: '#cbd5e1', font: { size: 11, weight: '600' } },
                        ticks: { color: '#64748b', backdropColor: 'transparent', stepSize: 20 },
                        min: 0,
                        max: 100
                    }
                },
                plugins: { legend: { display: false } }
            }
        });
    }

    // Academic Evaluation Dialog
    const reportDialog = document.getElementById('report-dialog');
    document.getElementById('open-report-btn').addEventListener('click', () => {
        if (!currentEvaluationData) return;
        const d = currentEvaluationData;
        document.getElementById('report-candidate-name').textContent = getStudentName();
        document.getElementById('report-date').textContent = d.timestamp || new Date().toLocaleString();
        document.getElementById('report-scenario').textContent = d.scenario;
        document.getElementById('report-overall-score').textContent = `${d.overall_score}/100`;
        document.getElementById('report-grade').textContent = `Grade ${d.grade}`;
        document.getElementById('report-level').textContent = d.level;

        document.getElementById('rep-grammar').textContent = `${d.scores.grammar}%`;
        document.getElementById('rep-vocab').textContent = `${d.scores.vocabulary}%`;
        document.getElementById('rep-fillers').textContent = `${d.scores.filler_control}%`;
        document.getElementById('rep-fluency').textContent = `${d.scores.fluency}%`;

        document.getElementById('rep-words').textContent = d.metrics.word_count;
        document.getElementById('rep-fillers-count').textContent = `${d.metrics.total_fillers} (${d.metrics.filler_ratio}%)`;
        document.getElementById('rep-pace').textContent = d.metrics.wpm ? `${d.metrics.wpm} WPM` : 'N/A';
        document.getElementById('rep-confidence').textContent = `${d.confidence.score}/100`;

        const actionList = document.getElementById('report-action-items');
        actionList.replaceChildren();
        d.recommendations.forEach((r) => actionList.appendChild(el('li', '', r)));

        reportDialog.showModal();
    });

    document.getElementById('print-report-btn').addEventListener('click', () => window.print());

    // -------------------------------------------------------------------------
    // 6. TAB 2: AI MOCK INTERVIEWER
    // -------------------------------------------------------------------------
    const startInterviewBtn = document.getElementById('start-interview-btn');
    const interviewStage = document.getElementById('interview-stage');
    const interviewSummary = document.getElementById('interview-summary');
    const interviewAnswerInput = document.getElementById('interview-answer-input');
    const interviewMicBtn = document.getElementById('interview-mic-btn');
    const interviewMicStatus = document.getElementById('interview-mic-status');
    const interviewTimerEl = document.getElementById('interview-timer');
    const submitInterviewAnswerBtn = document.getElementById('submit-interview-answer-btn');
    const interviewFeedbackBox = document.getElementById('interview-feedback-box');
    const nextInterviewBtn = document.getElementById('next-interview-btn');

    let ivState = { track: null, idx: 0, results: [], startTime: null, duration: 0, timer: null };
    let ivRecognition = null;
    let ivRecording = false;

    if (SpeechRecognition) {
        ivRecognition = new SpeechRecognition();
        ivRecognition.continuous = true;
        ivRecognition.interimResults = true;
        ivRecognition.lang = 'en-US';

        ivRecognition.onstart = () => {
            ivRecording = true;
            ivState.startTime = Date.now();
            interviewMicBtn.classList.add('bg-rose-600', 'recording-pulse');
            interviewMicBtn.classList.remove('bg-indigo-600');
            interviewMicStatus.textContent = 'Recording your interview answer...';
            ivState.timer = setInterval(() => {
                const sec = Math.floor((Date.now() - ivState.startTime) / 1000);
                ivState.duration = sec;
                interviewTimerEl.textContent = `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;
            }, 1000);
        };

        ivRecognition.onresult = (event) => {
            let txt = '';
            for (let i = 0; i < event.results.length; i++) {
                txt += event.results[i][0].transcript;
            }
            interviewAnswerInput.value = txt;
        };

        ivRecognition.onend = () => stopInterviewMic();
        ivRecognition.onerror = () => stopInterviewMic();
    } else {
        interviewMicBtn.disabled = true;
    }

    function stopInterviewMic() {
        if (!ivRecording) return;
        ivRecording = false;
        clearInterval(ivState.timer);
        interviewMicBtn.classList.remove('bg-rose-600', 'recording-pulse');
        interviewMicBtn.classList.add('bg-indigo-600');
        interviewMicStatus.textContent = 'Click mic to speak your answer, or type below';
    }

    interviewMicBtn.addEventListener('click', () => {
        if (!ivRecognition) return;
        if (ivRecording) {
            ivRecognition.stop();
            stopInterviewMic();
        } else {
            ivRecognition.start();
        }
    });

    startInterviewBtn.addEventListener('click', async () => {
        const trackId = document.getElementById('interview-track-select').value;
        const count = Number(document.getElementById('interview-count-select').value);

        const res = await fetch('/api/interview/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ track_id: trackId, count })
        });
        const payload = await res.json();
        if (payload.status !== 'success') return;

        ivState = { track: payload.track, idx: 0, results: [], startTime: null, duration: 0, timer: null };
        interviewSummary.classList.add('hidden');
        interviewStage.classList.remove('hidden');
        showInterviewQuestion();
    });

    function showInterviewQuestion() {
        const q = ivState.track.questions[ivState.idx];
        document.getElementById('interview-progress-badge').textContent =
            `Question ${ivState.idx + 1} of ${ivState.track.questions.length} (${q.focus})`;
        document.getElementById('interview-track-title').textContent = ivState.track.title;
        document.getElementById('interview-question-text').textContent = q.question;
        document.getElementById('interview-question-tip').textContent = `Tip: ${q.tip}`;

        interviewAnswerInput.value = '';
        ivState.duration = 0;
        interviewTimerEl.textContent = '00:00';
        interviewFeedbackBox.classList.add('hidden');
        submitInterviewAnswerBtn.disabled = false;

        speakText(q.question, 0.98);
    }

    document.getElementById('speak-question-btn').addEventListener('click', () => {
        if (ivState.track) {
            speakText(ivState.track.questions[ivState.idx].question, 0.98);
        }
    });

    submitInterviewAnswerBtn.addEventListener('click', async () => {
        const answer = interviewAnswerInput.value.trim();
        if (!answer) {
            alert('Please speak or type your answer before submitting.');
            return;
        }
        if (ivRecording && ivRecognition) {
            ivRecognition.stop();
            stopInterviewMic();
        }

        const q = ivState.track.questions[ivState.idx];
        submitInterviewAnswerBtn.disabled = true;
        submitInterviewAnswerBtn.textContent = 'Evaluating...';

        try {
            const res = await fetch('/api/interview/answer', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    track_id: ivState.track.id,
                    question: q.question,
                    keywords: q.keywords,
                    answer,
                    duration_seconds: ivState.duration > 0 ? ivState.duration : null,
                    student_name: getStudentName(),
                    gemini_api_key: getGeminiKey()
                })
            });
            const payload = await res.json();
            if (payload.status !== 'success') {
                alert(payload.message || 'Evaluation failed.');
                submitInterviewAnswerBtn.disabled = false;
                return;
            }

            const data = payload.data;
            ivState.results.push({ question: q.question, ...data });

            document.getElementById('iv-q-score').textContent = data.interview_score;
            document.getElementById('iv-q-fluency').textContent = `${data.nlp.overall_score}/100`;
            document.getElementById('iv-q-depth').textContent = `${data.content_score}/100`;

            const notesList = document.getElementById('iv-content-notes');
            notesList.replaceChildren();
            data.content_feedback.forEach((n) => notesList.appendChild(el('li', '', n)));

            document.getElementById('iv-pro-rewrite').textContent = data.nlp.rewritten_text;
            document.getElementById('iv-follow-up').textContent = data.follow_up_question;

            nextInterviewBtn.textContent =
                ivState.idx + 1 < ivState.track.questions.length ? 'Next Question' : 'Finish & View Final Scorecard';
            interviewFeedbackBox.classList.remove('hidden');
            speakText(data.follow_up_question, 1.0);
        } finally {
            submitInterviewAnswerBtn.disabled = false;
            submitInterviewAnswerBtn.replaceChildren(el('i', 'fas fa-paper-plane'), el('span', '', ' Submit Answer for Review'));
        }
    });

    nextInterviewBtn.addEventListener('click', async () => {
        if (ivState.idx + 1 < ivState.track.questions.length) {
            ivState.idx += 1;
            showInterviewQuestion();
        } else {
            const avg =
                ivState.results.reduce((acc, r) => acc + r.interview_score, 0) /
                Math.max(1, ivState.results.length);
            const roundedAvg = Math.round(avg * 10) / 10;

            await fetch('/api/interview/complete', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    student_name: getStudentName(),
                    track_id: ivState.track.id,
                    track_title: ivState.track.title,
                    question_count: ivState.results.length,
                    avg_score: roundedAvg,
                    summary: { questions: ivState.results.map((r) => ({ q: r.question, score: r.interview_score })) }
                })
            });

            interviewStage.classList.add('hidden');
            interviewSummary.classList.remove('hidden');
            document.getElementById('iv-final-score').textContent = roundedAvg;

            const breakdown = document.getElementById('iv-summary-breakdown');
            breakdown.replaceChildren();
            ivState.results.forEach((r, i) => {
                const row = el('div', 'p-4 rounded-xl bg-slate-900/70 border border-slate-800 flex flex-wrap justify-between gap-2 text-xs');
                row.appendChild(el('span', 'font-semibold text-slate-200', `Q${i + 1}: ${r.question}`));
                row.appendChild(el('span', 'font-mono font-bold text-emerald-400', `Score: ${r.interview_score}/100`));
                breakdown.appendChild(row);
            });
        }
    });

    document.getElementById('restart-interview-btn').addEventListener('click', () => {
        interviewSummary.classList.add('hidden');
        startInterviewBtn.click();
    });

    // -------------------------------------------------------------------------
    // 7. TAB 3: VOCABULARY & PRONUNCIATION LAB
    // -------------------------------------------------------------------------
    let vocabLoaded = false;
    let quizQuestions = [];
    let quizIdx = 0;
    let quizCorrect = 0;
    let quizAnswered = 0;

    async function loadVocabLab() {
        vocabLoaded = true;
        const [bankRes, quizRes] = await Promise.all([
            fetch('/api/vocab/bank').then((r) => r.json()),
            fetch('/api/vocab/quiz?count=6').then((r) => r.json())
        ]);

        if (bankRes.status === 'success') {
            renderVocabCards(bankRes.items);
        }
        if (quizRes.status === 'success') {
            startQuizSet(quizRes.questions);
        }
    }

    function renderVocabCards(items) {
        const grid = document.getElementById('vocab-cards-grid');
        grid.replaceChildren();

        items.forEach((item) => {
            const card = el('article', 'p-4 rounded-xl bg-slate-900/80 border border-slate-800 flex flex-col justify-between gap-3');

            const header = el('div', 'flex items-start justify-between gap-2');
            const titleWrap = el('div');
            titleWrap.appendChild(el('h4', 'text-base font-extrabold text-white', item.word));
            titleWrap.appendChild(el('span', 'text-xs font-mono text-indigo-300', `${item.phonetic} (${item.part_of_speech})`));
            header.appendChild(titleWrap);
            header.appendChild(el('span', 'text-[10px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30', `Replaces: "${item.replaces}"`));
            card.appendChild(header);

            card.appendChild(el('p', 'text-xs text-slate-300', item.meaning));
            card.appendChild(el('p', 'text-xs text-slate-400 italic', `"${item.example}"`));

            const actions = el('div', 'flex items-center gap-2 pt-2 border-t border-slate-800');
            const listenBtn = el('button', 'px-2.5 py-1.5 rounded-lg bg-indigo-600/20 hover:bg-indigo-600/40 text-indigo-200 text-xs font-semibold flex items-center gap-1', '');
            listenBtn.type = 'button';
            listenBtn.appendChild(el('i', 'fas fa-volume-high'));
            listenBtn.appendChild(document.createTextNode(' Normal'));
            listenBtn.addEventListener('click', () => speakText(`${item.word}. ${item.example}`, 1.0));

            const slowBtn = el('button', 'px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold', '0.7x Slow');
            slowBtn.type = 'button';
            slowBtn.addEventListener('click', () => speakText(item.word, 0.7));

            actions.appendChild(listenBtn);
            actions.appendChild(slowBtn);
            card.appendChild(actions);
            grid.appendChild(card);
        });
    }

    function startQuizSet(questions) {
        quizQuestions = questions;
        quizIdx = 0;
        quizCorrect = 0;
        quizAnswered = 0;
        renderQuizQuestion();
    }

    function renderQuizQuestion() {
        const promptEl = document.getElementById('quiz-question-prompt');
        const optionsEl = document.getElementById('quiz-options');
        const feedbackEl = document.getElementById('quiz-feedback');
        const nextBtn = document.getElementById('next-quiz-btn');
        const scorePill = document.getElementById('quiz-score-pill');

        scorePill.textContent = `Score: ${quizCorrect} / ${quizAnswered}`;
        feedbackEl.classList.add('hidden');
        nextBtn.classList.add('hidden');

        if (quizIdx >= quizQuestions.length) {
            promptEl.textContent = `Quiz Complete! You scored ${quizCorrect} out of ${quizQuestions.length}.`;
            optionsEl.replaceChildren();
            return;
        }

        const q = quizQuestions[quizIdx];
        promptEl.textContent = `Q${quizIdx + 1}: ${q.prompt}`;
        optionsEl.replaceChildren();

        q.choices.forEach((choice) => {
            const btn = el('button', 'p-3 rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-700 text-left text-sm font-semibold text-slate-200 transition', choice);
            btn.type = 'button';
            btn.addEventListener('click', async () => {
                Array.from(optionsEl.querySelectorAll('button')).forEach((b) => (b.disabled = true));
                const isCorrect = choice === q.answer;
                quizAnswered += 1;
                if (isCorrect) quizCorrect += 1;
                scorePill.textContent = `Score: ${quizCorrect} / ${quizAnswered}`;

                btn.classList.remove('border-slate-700');
                btn.classList.add(isCorrect ? 'border-emerald-500' : 'border-rose-500', isCorrect ? 'bg-emerald-500/20' : 'bg-rose-500/20');

                feedbackEl.className = `p-3 rounded-lg text-xs ${isCorrect ? 'bg-emerald-500/15 text-emerald-200 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-200 border border-rose-500/30'}`;
                feedbackEl.textContent = isCorrect
                    ? `Correct! "${q.answer}" (${q.phonetic}) — Example: "${q.example}"`
                    : `Not quite. The best upgrade is "${q.answer}" (${q.phonetic}) — Example: "${q.example}"`;
                feedbackEl.classList.remove('hidden');
                nextBtn.classList.remove('hidden');

                fetch('/api/vocab/attempt', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ word: q.answer, is_correct: isCorrect })
                }).catch(() => {});
            });
            optionsEl.appendChild(btn);
        });
    }

    document.getElementById('next-quiz-btn').addEventListener('click', () => {
        quizIdx += 1;
        renderQuizQuestion();
    });

    document.getElementById('refresh-quiz-btn').addEventListener('click', async () => {
        const res = await fetch('/api/vocab/quiz?count=6').then((r) => r.json());
        if (res.status === 'success') startQuizSet(res.questions);
    });

    // -------------------------------------------------------------------------
    // 8. TAB 4: PROGRESS & SQLITE ANALYTICS
    // -------------------------------------------------------------------------
    let trendChart = null;

    async function loadAnalyticsAndHistory() {
        try {
            const res = await fetch('/api/history?limit=30');
            const payload = await res.json();
            if (payload.status !== 'success') return;

            const { analytics, sessions } = payload;
            document.getElementById('kpi-sessions').textContent = analytics.total_sessions;
            document.getElementById('kpi-avg').textContent = analytics.avg_score;
            document.getElementById('kpi-best').textContent = analytics.best_score;
            document.getElementById('kpi-words').textContent = analytics.total_words;
            document.getElementById('kpi-vocab-acc').textContent = `${analytics.vocab_accuracy}%`;

            renderTrendChart(analytics.trend || []);
            renderHistoryTable(sessions || []);
        } catch (err) {
            console.error('Failed loading analytics:', err);
        }
    }

    function renderTrendChart(trend) {
        const ctx = document.getElementById('trend-line-chart');
        if (!ctx) return;
        if (trendChart) trendChart.destroy();

        const labels = trend.map((t, i) => `#${i + 1} (${t.created_at.slice(5, 16)})`);
        trendChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels,
                datasets: [
                    {
                        label: 'Overall Score',
                        data: trend.map((t) => t.overall_score),
                        borderColor: '#818cf8',
                        backgroundColor: 'rgba(129, 140, 248, 0.15)',
                        fill: true,
                        tension: 0.3
                    },
                    {
                        label: 'Grammar',
                        data: trend.map((t) => t.grammar_score),
                        borderColor: '#f43f5e',
                        tension: 0.3
                    },
                    {
                        label: 'Filler Control',
                        data: trend.map((t) => t.filler_score),
                        borderColor: '#fbbf24',
                        tension: 0.3
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { min: 0, max: 100, grid: { color: 'rgba(255,255,255,0.06)' }, ticks: { color: '#94a3b8' } },
                    x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#94a3b8', maxRotation: 25 } }
                },
                plugins: {
                    legend: { labels: { color: '#e2e8f0' } }
                }
            }
        });
    }

    function renderHistoryTable(sessions) {
        const tbody = document.getElementById('history-table-body');
        tbody.replaceChildren();

        if (!sessions.length) {
            const tr = el('tr');
            const td = el('td', 'p-4 text-center text-slate-400', 'No sessions recorded yet. Analyze a speech or complete a mock interview!');
            td.colSpan = 8;
            tr.appendChild(td);
            tbody.appendChild(tr);
            return;
        }

        sessions.forEach((s) => {
            const tr = el('tr', 'hover:bg-slate-900/50 transition');
            tr.appendChild(el('td', 'p-3 text-slate-400 font-mono whitespace-nowrap', s.created_at));
            tr.appendChild(el('td', 'p-3 font-semibold text-slate-200', s.student_name));
            tr.appendChild(el('td', 'p-3 text-slate-300', s.scenario));
            tr.appendChild(el('td', 'p-3 font-mono font-bold text-indigo-300', String(s.overall_score)));
            tr.appendChild(el('td', 'p-3 font-bold text-emerald-400', s.grade));
            tr.appendChild(el('td', 'p-3 font-mono text-slate-300', String(s.word_count)));
            tr.appendChild(el('td', 'p-3 font-mono text-amber-300', String(s.filler_count)));

            const actionTd = el('td', 'p-3');
            const delBtn = el('button', 'px-2.5 py-1 rounded bg-rose-500/15 hover:bg-rose-500/30 text-rose-300 font-semibold transition', 'Delete');
            delBtn.type = 'button';
            delBtn.setAttribute('aria-label', `Delete session ${s.id}`);
            delBtn.addEventListener('click', async () => {
                const res = await fetch(`/api/history/${s.id}`, { method: 'DELETE' });
                if (res.ok) loadAnalyticsAndHistory();
            });
            actionTd.appendChild(delBtn);
            tr.appendChild(actionTd);
            tbody.appendChild(tr);
        });
    }

    document.getElementById('refresh-analytics-btn').addEventListener('click', loadAnalyticsAndHistory);
});
