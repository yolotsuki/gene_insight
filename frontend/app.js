// 前端应用逻辑
const API_BASE_URL = 'http://localhost:8000'; // 后端API地址

// DOM元素
const fileInput = document.getElementById('fileInput');
const uploadArea = document.getElementById('uploadArea');
const loadingSection = document.getElementById('loadingSection');
const resultSection = document.getElementById('resultSection');
const errorSection = document.getElementById('errorSection');
const loadingText = document.getElementById('loadingText');

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    setupFileUpload();
    initParticles();
});

// 初始化粒子背景
function initParticles() {
    const canvas = document.getElementById('particlesCanvas');
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    const particles = [];
    const particleCount = 50;
    
    // 设置画布大小
    function resizeCanvas() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);
    
    // 创建粒子
    class Particle {
        constructor() {
            this.x = Math.random() * canvas.width;
            this.y = Math.random() * canvas.height;
            this.size = Math.random() * 2 + 1;
            this.speedX = Math.random() * 0.5 - 0.25;
            this.speedY = Math.random() * 0.5 - 0.25;
            this.opacity = Math.random() * 0.5 + 0.2;
            this.color = `rgba(${Math.random() > 0.5 ? '102, 126, 234' : '118, 75, 162'}, ${this.opacity})`;
        }
        
        update() {
            this.x += this.speedX;
            this.y += this.speedY;
            
            if (this.x > canvas.width) this.x = 0;
            if (this.x < 0) this.x = canvas.width;
            if (this.y > canvas.height) this.y = 0;
            if (this.y < 0) this.y = canvas.height;
        }
        
        draw() {
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
            ctx.fillStyle = this.color;
            ctx.fill();
        }
    }
    
    // 初始化粒子
    for (let i = 0; i < particleCount; i++) {
        particles.push(new Particle());
    }
    
    // 绘制连接线
    function drawConnections() {
        for (let i = 0; i < particles.length; i++) {
            for (let j = i + 1; j < particles.length; j++) {
                const dx = particles[i].x - particles[j].x;
                const dy = particles[i].y - particles[j].y;
                const distance = Math.sqrt(dx * dx + dy * dy);
                
                if (distance < 150) {
                    ctx.beginPath();
                    ctx.strokeStyle = `rgba(102, 126, 234, ${0.2 * (1 - distance / 150)})`;
                    ctx.lineWidth = 0.5;
                    ctx.moveTo(particles[i].x, particles[i].y);
                    ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.stroke();
                }
            }
        }
    }
    
    // 动画循环
    function animate() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        
        particles.forEach(particle => {
            particle.update();
            particle.draw();
        });
        
        drawConnections();
        
        requestAnimationFrame(animate);
    }
    
    animate();
}

// 设置文件上传
function setupFileUpload() {
    const selectFileBtn = document.getElementById('selectFileBtn');
    
    // 点击上传区域（排除按钮）
    uploadArea.addEventListener('click', (e) => {
        // 如果点击的是按钮或其子元素，不处理（按钮有自己的点击处理）
        if (e.target === selectFileBtn || selectFileBtn.contains(e.target)) {
            return;
        }
        fileInput.click();
    });
    
    // 点击选择文件按钮
    selectFileBtn.addEventListener('click', (e) => {
        e.stopPropagation(); // 阻止事件冒泡到uploadArea
        fileInput.click();
    });

    // 文件选择
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFile(e.target.files[0]);
            // 重置文件输入，允许再次选择相同文件
            e.target.value = '';
        }
    });

    // 拖拽上传
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        
        if (e.dataTransfer.files.length > 0) {
            handleFile(e.dataTransfer.files[0]);
        }
    });
}

// 处理文件上传
async function handleFile(file) {
    // 验证文件类型
    const validExtensions = ['.fasta', '.fa', '.fas', '.fna', '.ffn', '.faa', '.frn'];
    const fileName = file.name.toLowerCase();
    const isValid = validExtensions.some(ext => fileName.endsWith(ext));

    if (!isValid) {
        showError('不支持的文件格式。请上传FASTA格式文件。');
        return;
    }

    // 验证文件大小（限制10MB）
    if (file.size > 10 * 1024 * 1024) {
        showError('文件大小不能超过10MB。');
        return;
    }

    // 隐藏其他区域，显示加载
    hideAllSections();
    loadingSection.style.display = 'block';
    
    // 重置所有步骤状态
    resetProgressSteps();

    try {
        // 创建FormData
        const formData = new FormData();
        formData.append('file', file);

        // 使用EventSource监听SSE进度更新
        // 注意：EventSource不支持POST，所以我们需要使用fetch + ReadableStream
        const response = await fetch(`${API_BASE_URL}/api/analyze`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || '分析失败');
        }

        // 读取SSE流
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            
            if (done) {
                break;
            }

            // 解码数据块
            buffer += decoder.decode(value, { stream: true });
            
            // 处理完整的SSE消息（以\n\n结尾）
            const parts = buffer.split('\n\n');
            buffer = parts.pop() || ''; // 保留最后一个不完整的消息

            for (const part of parts) {
                if (!part.trim()) continue;
                
                // SSE格式：每行以"data: "开头
                const lines = part.split('\n');
                let dataLine = '';
                
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        dataLine = line.substring(6);
                        break;
                    }
                }
                
                if (dataLine) {
                    try {
                        const data = JSON.parse(dataLine);
                        handleProgressUpdate(data);
                    } catch (e) {
                        console.error('解析SSE数据失败:', e, '原始数据:', dataLine);
                    }
                }
            }
        }

        // 处理剩余的buffer
        if (buffer.trim()) {
            const lines = buffer.split('\n');
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.substring(6));
                        handleProgressUpdate(data);
                    } catch (e) {
                        console.error('解析SSE数据失败:', e);
                    }
                }
            }
        }

    } catch (error) {
        console.error('分析错误:', error);
        showError(error.message || '分析过程中出现错误，请重试。');
    }
}

// 处理进度更新
function handleProgressUpdate(data) {
    if (data.status === 'error') {
        showError(data.error || '分析过程中出现错误，请重试。');
        return;
    }

    if (data.status === 'done' || data.success) {
        // 分析完成，显示结果
        if (data.result) {
            setTimeout(() => {
                displayResult(data.result);
            }, 500);
        }
        return;
    }

    // 更新进度步骤
    if (data.step) {
        const stepMessages = {
            1: '解析序列',
            2: '分析序列基本信息',
            3: 'BLAST比对',
            4: '功能域识别',
            5: '通路分析',
            6: '生成报告'
        };

        const stepText = stepMessages[data.step] || `步骤 ${data.step}`;
        updateLoadingStep(data.step, stepText, data.status);
        
        // 更新加载文本
        if (data.message) {
            loadingText.textContent = data.message;
        }
    } else if (data.message) {
        // 如果没有step但有message，只更新文本
        loadingText.textContent = data.message;
    }
}

// 重置进度步骤
function resetProgressSteps() {
    const defaultTexts = {
        1: '解析序列',
        2: '分析序列基本信息',
        3: 'BLAST比对',
        4: '功能域识别',
        5: '通路分析',
        6: '生成报告'
    };
    
    for (let i = 1; i <= 6; i++) {
        const stepEl = document.getElementById(`step${i}`);
        if (stepEl) {
            stepEl.classList.remove('active', 'completed');
            const icon = stepEl.querySelector('.step-icon');
            const text = stepEl.querySelector('.step-text');
            if (icon) icon.textContent = '○';
            if (text) {
                text.textContent = defaultTexts[i] || `步骤 ${i}`;
            }
        }
    }
}

// 更新加载步骤
function updateLoadingStep(step, text, status = 'progress') {
    // 完成之前的步骤
    for (let i = 1; i < step; i++) {
        const stepEl = document.getElementById(`step${i}`);
        if (stepEl) {
            stepEl.classList.remove('active');
            stepEl.classList.add('completed');
            const icon = stepEl.querySelector('.step-icon');
            if (icon) icon.textContent = '✓';
        }
    }

    // 更新当前步骤
    const currentStep = document.getElementById(`step${step}`);
    if (!currentStep) return;

    if (status === 'completed') {
        // 步骤完成
        currentStep.classList.remove('active');
        currentStep.classList.add('completed');
        const icon = currentStep.querySelector('.step-icon');
        if (icon) icon.textContent = '✓';
    } else if (status === 'progress') {
        // 步骤进行中
        currentStep.classList.add('active');
        currentStep.classList.remove('completed');
        const icon = currentStep.querySelector('.step-icon');
        if (icon) icon.textContent = '⏳';
    }

    // 更新步骤文本
    const stepText = currentStep.querySelector('.step-text');
    if (stepText && text) {
        stepText.textContent = text;
    }
}


// 显示序列信息
function displaySequenceInfo(sequenceInfo) {
    const seqTypeMap = {
        'protein': '蛋白质',
        'dna': 'DNA',
        'rna': 'RNA'
    };

    const seqType = seqTypeMap[sequenceInfo.type] || sequenceInfo.type;
    const unit = sequenceInfo.type === 'protein' ? '氨基酸' : '碱基';

    const html = `
        <div class="info-item">
            <strong>序列ID</strong>
            <span>${sequenceInfo.id || '未知'}</span>
        </div>
        <div class="info-item">
            <strong>序列类型</strong>
            <span>${seqType}</span>
        </div>
        <div class="info-item">
            <strong>序列长度</strong>
            <span>${sequenceInfo.length} ${unit}</span>
        </div>
        ${sequenceInfo.statistics && sequenceInfo.statistics.gc_content ? `
        <div class="info-item">
            <strong>GC含量</strong>
            <span>${sequenceInfo.statistics.gc_content}%</span>
        </div>
        ` : ''}
    `;

    document.getElementById('sequenceInfo').innerHTML = html;
}

// 显示BLAST结果
function displayBlastResult(blastResult) {
    const blastCard = document.getElementById('blastCard');
    const blastDiv = document.getElementById('blastResult');

    // 检查BLAST结果状态
    if (!blastResult) {
        // BLAST结果完全为空（可能是BLAST比对失败或未执行）
        blastDiv.innerHTML = `
            <div class="blast-item">
                <p style="color: #e74c3c;"><strong>⚠️ BLAST比对未执行或失败</strong></p>
                <p>BLAST比对可能由于以下原因未执行：</p>
                <ul style="margin-left: 20px; margin-top: 10px;">
                    <li>网络连接问题，无法连接到NCBI BLAST服务器</li>
                    <li>BLAST服务超时</li>
                    <li>序列格式问题</li>
                </ul>
                <p style="margin-top: 10px; color: #666;">请检查后端日志了解详细错误信息，或重试上传文件。</p>
            </div>
        `;
        return;
    }

    // 检查BLAST是否执行
    if (blastResult.error) {
        // BLAST执行失败
        blastDiv.innerHTML = `
            <div class="blast-item">
                <p style="color: #e74c3c;"><strong>⚠️ BLAST比对失败</strong></p>
                <p><strong>错误信息：</strong>${blastResult.error || '未知错误'}</p>
                <p style="margin-top: 10px;">可能的原因：</p>
                <ul style="margin-left: 20px; margin-top: 10px;">
                    <li>网络连接问题，无法连接到NCBI BLAST服务器</li>
                    <li>BLAST服务超时（序列过长）</li>
                    <li>NCBI服务器暂时不可用</li>
                </ul>
                <p style="margin-top: 10px; color: #666;">请检查后端日志获取详细错误信息，或稍后重试。</p>
            </div>
        `;
        return;
    }

    // 有BLAST结果但没有匹配
    if (!blastResult.best_hit) {
        // 检查是否有alignments但没有best_hit（异常情况）
        if (blastResult.alignments && blastResult.alignments.length > 0) {
            // 有alignments但没有best_hit，显示alignments
            let html = '<div class="blast-item"><p><strong>找到以下匹配：</strong></p><ul>';
            blastResult.alignments.forEach((align, idx) => {
                html += `<li>${idx + 1}. ${align.title || '未知序列'}</li>`;
            });
            html += '</ul></div>';
            blastDiv.innerHTML = html;
            return;
        }
        
        // 检查BLAST是否执行
        const executed = blastResult.blast_executed !== false; // 默认为true（如果字段不存在）
        const statusMsg = executed 
            ? '<p style="margin-top: 10px; color: #27ae60;">✓ BLAST比对已成功执行，但未找到显著匹配（E-value < 0.001）</p>'
            : '<p style="margin-top: 10px; color: #e74c3c;">⚠️ BLAST比对可能未正确执行</p>';
        
        // 真正的未找到匹配
        blastDiv.innerHTML = `
            <div class="blast-item">
                <p><strong>未找到显著匹配</strong></p>
                <p>在NCBI数据库中未找到与上传序列显著相似的已知序列（E-value < 0.001）。可能的原因：</p>
                <ul style="margin-left: 20px; margin-top: 10px;">
                    <li>序列较短或质量较低</li>
                    <li>这是一个全新的或高度变异的序列</li>
                    <li>需要调整BLAST参数（当前E-value阈值：0.001）</li>
                    <li>序列数据库中没有相关记录</li>
                </ul>
                ${statusMsg}
                ${blastResult.message ? `<p style="margin-top: 5px; color: #666; font-size: 0.9em;">${blastResult.message}</p>` : ''}
            </div>
        `;
        return;
    }

    const bestHit = blastResult.best_hit;
    const alignments = blastResult.alignments || [];
    const numMatches = alignments.length;
    
    // 提取易读的标题（去除accession number等）
    function getReadableTitle(title) {
        if (!title) return '未知';
        if (title.includes('|')) {
            const parts = title.split('|');
            // 通常格式: accession|name|description，取最后一个作为描述
            return parts.length > 2 ? parts[parts.length - 1].trim() : title;
        }
        return title;
    }
    
    // 获取最佳匹配的HSP信息
    function getBestHSP(alignment) {
        if (alignment.hsps && alignment.hsps.length > 0) {
            return alignment.hsps[0]; // 返回第一个HSP（通常是最好的）
        }
        return null;
    }
    
    let html = `
        <div class="blast-item">
            <h4>最佳匹配序列</h4>
            <p><strong>标题：</strong>${getReadableTitle(bestHit.title)}</p>
            ${bestHit.e_value ? `
            <p><strong>E-value：</strong><span class="e-value">${formatEValue(bestHit.e_value)}</span></p>
            ` : ''}
            ${bestHit.identity ? `
            <p><strong>相似度：</strong><span class="identity">${bestHit.identity}%</span></p>
            ` : ''}
            ${bestHit.bit_score ? `
            <p><strong>Bit Score：</strong>${bestHit.bit_score.toFixed(2)}</p>
            ` : ''}
        </div>
    `;

    // 显示所有匹配（如果有多个）
    if (numMatches > 1) {
        html += `
            <div class="blast-matches-container" style="margin-top: 20px;">
                <button class="btn-toggle-matches" onclick="toggleBlastMatches()" style="
                    background: #667eea;
                    color: white;
                    border: none;
                    padding: 10px 20px;
                    border-radius: 6px;
                    cursor: pointer;
                    font-size: 0.95em;
                    font-weight: 600;
                    width: 100%;
                    transition: all 0.3s ease;
                ">
                    <span id="matchesToggleText">▼ 展开查看所有 ${numMatches} 个显著匹配</span>
                </button>
                <div id="allMatchesList" style="display: none; margin-top: 15px;">
                    ${alignments.map((align, idx) => {
                        const hsp = getBestHSP(align);
                        const isBest = idx === 0;
                        const title = getReadableTitle(align.title || '未知序列');
                        
                        let matchHtml = `
                            <div class="blast-match-item" style="
                                background: ${isBest ? '#e8f5e9' : 'white'};
                                padding: 15px;
                                border-radius: 8px;
                                margin-bottom: 12px;
                                border-left: 4px solid ${isBest ? '#4caf50' : '#667eea'};
                            ">
                                <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 10px;">
                                    <h5 style="margin: 0; color: #333; font-size: 1em; word-wrap: break-word; flex: 1;">
                                        ${idx + 1}. ${isBest ? '⭐ ' : ''}${title}
                                    </h5>
                                    ${isBest ? '<span style="color: #4caf50; font-size: 0.85em; font-weight: 600; margin-left: 10px;">最佳匹配</span>' : ''}
                                </div>`;
                        
                        if (hsp) {
                            matchHtml += `
                                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-top: 10px; font-size: 0.9em;">`;
                            
                            if (hsp.e_value) {
                                matchHtml += `
                                    <div>
                                        <strong style="color: #666;">E-value:</strong>
                                        <span class="e-value" style="color: #ff9800; font-weight: 600;">${formatEValue(hsp.e_value)}</span>
                                    </div>`;
                            }
                            
                            if (hsp.identity !== undefined && hsp.identity !== null) {
                                matchHtml += `
                                    <div>
                                        <strong style="color: #666;">相似度:</strong>
                                        <span class="identity" style="color: #4caf50; font-weight: 600;">${hsp.identity}%</span>
                                    </div>`;
                            }
                            
                            if (hsp.bit_score) {
                                matchHtml += `
                                    <div>
                                        <strong style="color: #666;">Bit Score:</strong>
                                        <span style="color: #333;">${hsp.bit_score.toFixed(2)}</span>
                                    </div>`;
                            }
                            
                            if (hsp.alignment_length) {
                                matchHtml += `
                                    <div>
                                        <strong style="color: #666;">比对长度:</strong>
                                        <span style="color: #333;">${hsp.alignment_length}</span>
                                    </div>`;
                            }
                            
                            matchHtml += `</div>`;
                            
                            if (hsp.query_start && hsp.query_end) {
                                matchHtml += `
                                    <div style="margin-top: 8px; font-size: 0.85em; color: #666;">
                                        查询序列位置: ${hsp.query_start}-${hsp.query_end} | 
                                        匹配序列长度: ${align.length || '未知'}
                                    </div>`;
                            }
                        }
                        
                        matchHtml += `</div>`;
                        return matchHtml;
                    }).join('')}
                </div>
            </div>
        `;
    }

    blastDiv.innerHTML = html;
}

// 显示数据可视化
function displayVisualizations(sequenceInfo) {
    const container = document.getElementById('visualizationContainer');
    if (!container) return;
    
    const stats = sequenceInfo.statistics || {};
    const seqType = sequenceInfo.type;
    
    // 清空容器
    container.innerHTML = '';
    
    if (seqType === 'protein' && stats.amino_acid_composition) {
        // 蛋白质序列：显示氨基酸组成饼图和分析
        const aaData = stats.amino_acid_composition;
        const labels = Object.keys(aaData).sort();
        const data = labels.map(aa => aaData[aa]);
        const aaAnalysis = stats.aa_analysis || {};
        
        // 氨基酸组成分析统计卡片
        if (aaAnalysis && Object.keys(aaAnalysis).length > 0) {
            const analysisContainer = document.createElement('div');
            analysisContainer.style.marginBottom = '20px';
            
            let analysisHtml = '<h4 style="margin-bottom: 15px; color: #667eea;">氨基酸组成分析</h4>';
            analysisHtml += '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px;">';
            
            // 疏水性/亲水性
            if (aaAnalysis.hydrophobic && aaAnalysis.hydrophilic) {
                analysisHtml += `
                    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 15px; border-radius: 8px; color: white;">
                        <div style="font-size: 0.9em; opacity: 0.9; margin-bottom: 5px;">疏水性氨基酸</div>
                        <div style="font-size: 1.8em; font-weight: 600;">${aaAnalysis.hydrophobic.percentage}%</div>
                        <div style="font-size: 0.8em; opacity: 0.8; margin-top: 5px;">${aaAnalysis.hydrophobic.count} 个</div>
                    </div>
                    <div style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); padding: 15px; border-radius: 8px; color: white;">
                        <div style="font-size: 0.9em; opacity: 0.9; margin-bottom: 5px;">亲水性氨基酸</div>
                        <div style="font-size: 1.8em; font-weight: 600;">${aaAnalysis.hydrophilic.percentage}%</div>
                        <div style="font-size: 0.8em; opacity: 0.8; margin-top: 5px;">${aaAnalysis.hydrophilic.count} 个</div>
                    </div>
                `;
            }
            
            // 电荷分析
            if (aaAnalysis.positive_charged && aaAnalysis.negative_charged) {
                analysisHtml += `
                    <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding: 15px; border-radius: 8px; color: white;">
                        <div style="font-size: 0.9em; opacity: 0.9; margin-bottom: 5px;">正电荷氨基酸</div>
                        <div style="font-size: 1.8em; font-weight: 600;">${aaAnalysis.positive_charged.percentage}%</div>
                        <div style="font-size: 0.8em; opacity: 0.8; margin-top: 5px;">${aaAnalysis.positive_charged.count} 个</div>
                    </div>
                    <div style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%); padding: 15px; border-radius: 8px; color: white;">
                        <div style="font-size: 0.9em; opacity: 0.9; margin-bottom: 5px;">负电荷氨基酸</div>
                        <div style="font-size: 1.8em; font-weight: 600;">${aaAnalysis.negative_charged.percentage}%</div>
                        <div style="font-size: 0.8em; opacity: 0.8; margin-top: 5px;">${aaAnalysis.negative_charged.count} 个</div>
                    </div>
                `;
                
                // 净电荷
                if (aaAnalysis.net_charge !== undefined) {
                    const chargeColor = aaAnalysis.net_charge > 0 ? '#f5576c' : (aaAnalysis.net_charge < 0 ? '#38f9d7' : '#9e9e9e');
                    analysisHtml += `
                        <div style="background: ${chargeColor}; padding: 15px; border-radius: 8px; color: white;">
                            <div style="font-size: 0.9em; opacity: 0.9; margin-bottom: 5px;">净电荷</div>
                            <div style="font-size: 1.8em; font-weight: 600;">${aaAnalysis.net_charge > 0 ? '+' : ''}${aaAnalysis.net_charge}</div>
                            <div style="font-size: 0.8em; opacity: 0.8; margin-top: 5px;">${aaAnalysis.net_charge > 0 ? '带正电' : (aaAnalysis.net_charge < 0 ? '带负电' : '中性')}</div>
                        </div>
                    `;
                }
            }
            
            // 芳香族氨基酸
            if (aaAnalysis.aromatic) {
                analysisHtml += `
                    <div style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); padding: 15px; border-radius: 8px; color: white;">
                        <div style="font-size: 0.9em; opacity: 0.9; margin-bottom: 5px;">芳香族氨基酸</div>
                        <div style="font-size: 1.8em; font-weight: 600;">${aaAnalysis.aromatic.percentage}%</div>
                        <div style="font-size: 0.8em; opacity: 0.8; margin-top: 5px;">${aaAnalysis.aromatic.count} 个</div>
                    </div>
                `;
            }
            
            analysisHtml += '</div>';
            
            // 分析总结
            if (aaAnalysis.summary) {
                analysisHtml += '<div style="background: #f8f9fa; padding: 15px; border-radius: 8px; border-left: 4px solid #667eea; margin-bottom: 20px;">';
                analysisHtml += '<h5 style="margin: 0 0 10px 0; color: #333;">分析总结</h5>';
                
                if (aaAnalysis.summary.features && aaAnalysis.summary.features.length > 0) {
                    analysisHtml += '<div style="margin-bottom: 10px;">';
                    analysisHtml += '<strong style="color: #667eea;">主要特征：</strong>';
                    analysisHtml += '<div style="display: flex; flex-wrap: wrap; gap: 8px; margin-top: 5px;">';
                    aaAnalysis.summary.features.forEach(feature => {
                        analysisHtml += `<span style="background: #667eea; color: white; padding: 4px 12px; border-radius: 12px; font-size: 0.85em;">${feature}</span>`;
                    });
                    analysisHtml += '</div></div>';
                }
                
                if (aaAnalysis.summary.observations && aaAnalysis.summary.observations.length > 0) {
                    analysisHtml += '<div><strong style="color: #667eea;">观察结果：</strong><ul style="margin: 5px 0 0 20px; color: #666;">';
                    aaAnalysis.summary.observations.forEach(obs => {
                        analysisHtml += `<li style="margin: 5px 0;">${obs}</li>`;
                    });
                    analysisHtml += '</ul></div>';
                }
                
                analysisHtml += '</div>';
            }
            
            analysisContainer.innerHTML = analysisHtml;
            container.appendChild(analysisContainer);
        }
        
        // 氨基酸组成饼图
        const chartContainer = document.createElement('div');
        chartContainer.style.marginTop = '20px';
        chartContainer.innerHTML = '<h4 style="margin-bottom: 15px; color: #667eea;">氨基酸组成分布</h4>';
        
        const canvas = document.createElement('canvas');
        canvas.id = 'aaCompositionChart';
        canvas.style.maxHeight = '400px';
        chartContainer.appendChild(canvas);
        container.appendChild(chartContainer);
        
        // 创建饼图
        new Chart(canvas, {
            type: 'pie',
            data: {
                labels: labels,
                datasets: [{
                    data: data,
                    backgroundColor: generateColors(labels.length)
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: {
                            boxWidth: 15,
                            padding: 10
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.parsed || 0;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((value / total) * 100).toFixed(1);
                                return `${label}: ${value} (${percentage}%)`;
                            }
                        }
                    }
                }
            }
        });
        
    } else if (seqType !== 'protein' && stats.base_composition) {
        // 核酸序列：显示碱基组成柱状图和GC含量
        const baseData = stats.base_composition;
        const labels = Object.keys(baseData).sort();
        const data = labels.map(base => baseData[base]);
        
        // GC含量显示
        if (stats.gc_content !== undefined) {
            const gcContainer = document.createElement('div');
            gcContainer.style.marginBottom = '20px';
            gcContainer.innerHTML = `
                <h4 style="margin-bottom: 15px; color: #667eea;">GC含量: ${stats.gc_content}%</h4>
                <div style="background: #f0f0f0; border-radius: 8px; height: 30px; position: relative; overflow: hidden;">
                    <div style="background: linear-gradient(90deg, #4caf50 0%, #8bc34a 100%); 
                                height: 100%; width: ${stats.gc_content}%; 
                                display: flex; align-items: center; justify-content: center; 
                                color: white; font-weight: 600; transition: width 0.5s ease;">
                        ${stats.gc_content}%
                    </div>
                </div>
            `;
            container.appendChild(gcContainer);
        }
        
        // 碱基组成柱状图
        const chartContainer = document.createElement('div');
        chartContainer.style.marginTop = '20px';
        chartContainer.innerHTML = '<h4 style="margin-bottom: 15px; color: #667eea;">碱基组成分布</h4>';
        
        const canvas = document.createElement('canvas');
        canvas.id = 'baseCompositionChart';
        chartContainer.appendChild(canvas);
        container.appendChild(chartContainer);
        
        // 创建柱状图
        new Chart(canvas, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: '碱基数量',
                    data: data,
                    backgroundColor: ['#667eea', '#764ba2', '#f093fb', '#4facfe']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const value = context.parsed.y || 0;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((value / total) * 100).toFixed(1);
                                return `${context.label}: ${value} (${percentage}%)`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
}

// 生成颜色数组
function generateColors(count) {
    const colors = [
        '#667eea', '#764ba2', '#f093fb', '#4facfe', '#00f2fe',
        '#43e97b', '#fa709a', '#fee140', '#30cfd0', '#a8edea',
        '#fed6e3', '#a8caba', '#5d4e75', '#ffecd2', '#fcb69f'
    ];
    
    const result = [];
    for (let i = 0; i < count; i++) {
        result.push(colors[i % colors.length]);
    }
    return result;
}

// 显示功能域结果
function displayDomainResult(domainResult, sequenceInfo) {
    const domainCard = document.getElementById('domainCard');
    const domainDiv = document.getElementById('domainResult');
    
    if (!domainResult || !domainResult.domains || domainResult.domains.length === 0) {
        domainCard.style.display = 'none';
        return;
    }
    
    domainCard.style.display = 'block';
    
    const domains = domainResult.domains;
    const source = domainResult.source || '未知';
    const seqLength = sequenceInfo.length || 0;
    
    // 判断是否为预测结果
    const isPredicted = domainResult.is_predicted !== false; // 默认为true（向后兼容）
    const reason = domainResult.reason || domainResult.note || "未知原因";
    
    let html = `
        <div style="margin-bottom: 20px;">
            <p><strong>识别到 ${domains.length} 个功能域/结构域</strong></p>
            <p style="color: #666; font-size: 0.9em;">数据来源: ${source}</p>
            ${isPredicted ? `
                <div style="margin-top: 15px; padding: 12px; background: #fff3e0; border-radius: 6px; border-left: 4px solid #ff9800;">
                    <div style="display: flex; align-items: start; gap: 10px;">
                        <span style="font-size: 1.2em;">⚠️</span>
                        <div style="flex: 1;">
                            <strong style="color: #ff9800; display: block; margin-bottom: 5px;">预测结果说明</strong>
                            <p style="color: #666; font-size: 0.9em; margin: 0; line-height: 1.5;">${reason}</p>
                            <p style="color: #999; font-size: 0.85em; margin-top: 5px; margin-bottom: 0;">提示：这是基于序列特征的预测，非真实功能域识别结果。如需准确结果，请确保BLAST比对结果中包含UniProt ID。</p>
                        </div>
                    </div>
                </div>
            ` : `
                <div style="margin-top: 15px; padding: 12px; background: #e8f5e9; border-radius: 6px; border-left: 4px solid #4caf50;">
                    <div style="display: flex; align-items: start; gap: 10px;">
                        <span style="font-size: 1.2em;">✓</span>
                        <div style="flex: 1;">
                            <strong style="color: #4caf50; display: block; margin-bottom: 5px;">真实查询结果</strong>
                            <p style="color: #666; font-size: 0.9em; margin: 0; line-height: 1.5;">${reason}</p>
                        </div>
                    </div>
                </div>
            `}
        </div>
    `;
    
    // 功能域可视化（序列条带图）
    if (seqLength > 0) {
        html += '<div style="margin-bottom: 20px;"><h4 style="margin-bottom: 10px; color: #667eea;">功能域位置分布</h4>';
        html += '<div style="background: #f0f0f0; border-radius: 8px; padding: 15px; position: relative; height: ' + (domains.length * 50 + 30) + 'px;">';
        html += '<div style="position: relative; height: 100%;">';
        
        // 绘制序列条带
        html += `<div style="position: absolute; top: ${domains.length * 50 + 10}px; left: 0; right: 0; 
                            height: 20px; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); 
                            border-radius: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1);"></div>`;
        
        // 绘制每个功能域
        domains.forEach((domain, index) => {
            const start = domain.start || 0;
            const end = domain.end || seqLength;
            const width = ((end - start) / seqLength) * 100;
            const left = (start / seqLength) * 100;
            const top = index * 50;
            
            const colors = ['#4caf50', '#ff9800', '#2196f3', '#9c27b0', '#f44336'];
            const color = colors[index % colors.length];
            
            html += `
                <div style="position: absolute; top: ${top}px; left: ${left}%; width: ${width}%; 
                            height: 30px; background: ${color}; border-radius: 6px; 
                            box-shadow: 0 2px 5px rgba(0,0,0,0.2); 
                            display: flex; align-items: center; padding: 0 8px; 
                            color: white; font-weight: 600; font-size: 0.85em; 
                            overflow: hidden; text-overflow: ellipsis; white-space: nowrap;"
                     title="${domain.name || '未知'} (${start}-${end})">
                    ${domain.name || '未知'}
                </div>
            `;
        });
        
        // 添加刻度
        html += '<div style="position: absolute; top: ' + (domains.length * 50 + 35) + 'px; left: 0; right: 0; display: flex; justify-content: space-between; font-size: 0.8em; color: #666;">';
        html += `<span>1</span><span>${seqLength}</span>`;
        html += '</div>';
        
        html += '</div></div></div>';
    }
    
    // 功能域详细信息列表
    html += '<div><h4 style="margin-bottom: 10px; color: #667eea;">功能域详细信息</h4>';
    html += '<div style="display: grid; gap: 10px;">';
    
    domains.forEach((domain, index) => {
        const colors = ['#e8f5e9', '#fff3e0', '#e3f2fd', '#f3e5f5', '#ffebee'];
        const color = colors[index % colors.length];
        
        html += `
            <div style="background: ${color}; padding: 15px; border-radius: 8px; 
                        border-left: 4px solid #667eea;">
                <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 8px;">
                    <h5 style="margin: 0; color: #333; font-size: 1em;">${index + 1}. ${domain.name || '未知功能域'}</h5>
                    <span style="color: #667eea; font-size: 0.85em; font-weight: 600;">
                        位置: ${domain.start || 0}-${domain.end || 0}
                    </span>
                </div>
                ${domain.description ? `<p style="color: #666; font-size: 0.9em; margin: 5px 0;">${domain.description}</p>` : ''}
                ${domain.database ? `<p style="color: #999; font-size: 0.85em; margin: 5px 0;">数据库: ${domain.database}</p>` : ''}
                ${domain.accession ? `<p style="color: #999; font-size: 0.85em; margin: 5px 0;">Accession: ${domain.accession}</p>` : ''}
            </div>
        `;
    });
    
    html += '</div></div>';
    
    domainDiv.innerHTML = html;
}

// 显示通路分析结果
function displayPathwayResult(pathwayResult) {
    const pathwayCard = document.getElementById('pathwayCard');
    const pathwayDiv = document.getElementById('pathwayResult');
    
    if (!pathwayResult) {
        pathwayCard.style.display = 'none';
        return;
    }
    
    pathwayCard.style.display = 'block';
    
    const keggPathways = pathwayResult.kegg_pathways || [];
    const goTerms = pathwayResult.go_terms || [];
    const source = pathwayResult.source || '未知';
    
    // 判断是否为预测结果
    const isPredicted = pathwayResult.is_predicted !== false; // 默认为true（向后兼容）
    const reason = pathwayResult.reason || pathwayResult.note || "未知原因";
    
    let html = `
        <div style="margin-bottom: 20px;">
            <p><strong>分析结果统计</strong></p>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-top: 10px;">
                <div style="background: #e8f5e9; padding: 15px; border-radius: 8px; text-align: center;">
                    <div style="font-size: 2em; color: #4caf50; font-weight: 600;">${keggPathways.length}</div>
                    <div style="color: #666; font-size: 0.9em;">KEGG通路</div>
                </div>
                <div style="background: #e3f2fd; padding: 15px; border-radius: 8px; text-align: center;">
                    <div style="font-size: 2em; color: #2196f3; font-weight: 600;">${goTerms.length}</div>
                    <div style="color: #666; font-size: 0.9em;">GO注释</div>
                </div>
            </div>
            <p style="color: #666; font-size: 0.9em; margin-top: 10px;">数据来源: ${source}</p>
            ${isPredicted ? `
                <div style="margin-top: 15px; padding: 12px; background: #fff3e0; border-radius: 6px; border-left: 4px solid #ff9800;">
                    <div style="display: flex; align-items: start; gap: 10px;">
                        <span style="font-size: 1.2em;">⚠️</span>
                        <div style="flex: 1;">
                            <strong style="color: #ff9800; display: block; margin-bottom: 5px;">推测结果说明</strong>
                            <p style="color: #666; font-size: 0.9em; margin: 0; line-height: 1.5;">${reason}</p>
                            <p style="color: #999; font-size: 0.85em; margin-top: 5px; margin-bottom: 0;">提示：这是基于序列特征的推测，非真实通路分析结果。如需准确结果，请确保BLAST比对结果中包含可识别的基因ID（如UniProt ID、RefSeq ID等）。</p>
                        </div>
                    </div>
                </div>
            ` : `
                <div style="margin-top: 15px; padding: 12px; background: #e8f5e9; border-radius: 6px; border-left: 4px solid #4caf50;">
                    <div style="display: flex; align-items: start; gap: 10px;">
                        <span style="font-size: 1.2em;">✓</span>
                        <div style="flex: 1;">
                            <strong style="color: #4caf50; display: block; margin-bottom: 5px;">真实查询结果</strong>
                            <p style="color: #666; font-size: 0.9em; margin: 0; line-height: 1.5;">${reason}</p>
                        </div>
                    </div>
                </div>
            `}
        </div>
    `;
    
    // KEGG通路展示
    if (keggPathways.length > 0) {
        html += '<div style="margin-bottom: 20px;"><h4 style="margin-bottom: 10px; color: #667eea;">KEGG通路</h4>';
        html += '<div style="display: grid; gap: 10px;">';
        
        keggPathways.forEach((pathway, index) => {
            const colors = ['#e8f5e9', '#fff3e0', '#e3f2fd', '#f3e5f5'];
            const color = colors[index % colors.length];
            
            html += `
                <div style="background: ${color}; padding: 15px; border-radius: 8px; 
                            border-left: 4px solid #4caf50;">
                    <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 5px;">
                        <h5 style="margin: 0; color: #333; font-size: 1em; flex: 1;">${pathway.name || '未知通路'}</h5>
                        <span style="color: #4caf50; font-size: 0.85em; font-weight: 600; margin-left: 10px;">
                            ${pathway.id || ''}
                        </span>
                    </div>
                    ${pathway.database ? `<p style="color: #999; font-size: 0.85em; margin: 5px 0;">数据库: ${pathway.database}</p>` : ''}
                    ${pathway.note ? `<p style="color: #666; font-size: 0.9em; margin-top: 5px; font-style: italic;">${pathway.note}</p>` : ''}
                </div>
            `;
        });
        
        html += '</div></div>';
    }
    
    // GO注释展示
    if (goTerms.length > 0) {
        html += '<div style="margin-bottom: 20px;"><h4 style="margin-bottom: 10px; color: #667eea;">GO注释</h4>';
        
        // 按类型分组
        const goByAspect = {
            'P': { name: '生物学过程', terms: [], color: '#4caf50' },
            'F': { name: '分子功能', terms: [], color: '#2196f3' },
            'C': { name: '细胞组分', terms: [], color: '#ff9800' }
        };
        
        goTerms.forEach(term => {
            const aspect = term.aspect || 'U';
            if (goByAspect[aspect]) {
                goByAspect[aspect].terms.push(term);
            } else {
                if (!goByAspect['U']) {
                    goByAspect['U'] = { name: '未知', terms: [], color: '#9e9e9e' };
                }
                goByAspect['U'].terms.push(term);
            }
        });
        
        Object.keys(goByAspect).forEach(aspect => {
            const group = goByAspect[aspect];
            if (group.terms.length > 0) {
                html += `<div style="margin-bottom: 15px;">`;
                html += `<h5 style="color: ${group.color}; margin-bottom: 8px; font-size: 0.95em;">${group.name}</h5>`;
                html += '<div style="display: grid; gap: 8px;">';
                
                group.terms.forEach((term, index) => {
                    html += `
                        <div style="background: white; padding: 12px; border-radius: 6px; 
                                    border-left: 3px solid ${group.color};">
                            <div style="display: flex; justify-content: space-between; align-items: start;">
                                <span style="color: #333; font-size: 0.9em; flex: 1;">${term.name || '未知'}</span>
                                <span style="color: #999; font-size: 0.8em; margin-left: 10px;">${term.id || ''}</span>
                            </div>
                            ${term.note ? `<p style="color: #666; font-size: 0.85em; margin-top: 5px; font-style: italic;">${term.note}</p>` : ''}
                        </div>
                    `;
                });
                
                html += '</div></div>';
            }
        });
        
        html += '</div>';
    }
    
    // 如果没有通路信息
    if (keggPathways.length === 0 && goTerms.length === 0) {
        html += `
            <div style="background: #fff3e0; padding: 20px; border-radius: 8px; text-align: center;">
                <p style="color: #666; margin: 0;">未找到通路信息</p>
                ${pathwayResult.note ? `<p style="color: #999; font-size: 0.9em; margin-top: 10px;">${pathwayResult.note}</p>` : ''}
            </div>
        `;
    }
    
    pathwayDiv.innerHTML = html;
}

// 显示LLM报告
function displayLLMReport(report) {
    const reportDiv = document.getElementById('llmReport');
    
    if (!report) {
        reportDiv.textContent = '报告生成失败，请重试。';
        return;
    }

    // 统一格式化报告文本 - 按正确顺序处理Markdown
    let formattedReport = report;
    
    // 1. 先处理标题（必须在处理换行之前，使用多行模式）
    // 处理一级标题 # 标题
    formattedReport = formattedReport.replace(/^#\s+(.+)$/gm, '<h3>$1</h3>');
    // 处理二级标题 ## 标题
    formattedReport = formattedReport.replace(/^##\s+(.+)$/gm, '<h4>$1</h4>');
    // 处理三级标题 ### 标题
    formattedReport = formattedReport.replace(/^###\s+(.+)$/gm, '<h4>$1</h4>');
    
    // 2. 处理Markdown加粗格式 **text** 转换为 <strong>
    formattedReport = formattedReport.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    
    // 3. 处理有序列表（数字开头，如 "1. "）
    formattedReport = formattedReport.replace(/^(\d+)\.\s+(.+)$/gm, '<li>$2</li>');
    
    // 4. 处理无序列表（- 或 * 开头）
    formattedReport = formattedReport.replace(/^[-*]\s+(.+)$/gm, '<li>$1</li>');
    
    // 5. 将连续的列表项包装在ul标签中
    formattedReport = formattedReport.replace(/(<li>.*<\/li>(\n|$))+/g, function(match) {
        return '<ul>' + match.replace(/\n/g, '') + '</ul>';
    });
    
    // 6. 处理段落：按双换行分割段落
    const paragraphs = formattedReport.split(/\n\n+/);
    formattedReport = paragraphs.map(para => {
        para = para.trim();
        if (!para) return '';
        
        // 如果已经是HTML标签（如h3, h4, ul），直接返回
        if (para.match(/^<(h[1-6]|ul|li)/)) {
            return para;
        }
        
        // 将单换行转换为<br>，并包装在<p>标签中
        para = para.replace(/\n/g, '<br>');
        return `<p>${para}</p>`;
    }).join('\n');
    
    // 7. 清理多余的空白和空段落
    formattedReport = formattedReport.replace(/\s*<p>\s*<\/p>\s*/g, '');
    formattedReport = formattedReport.replace(/(<\/h[1-6]>\s*<p>)/g, '$1');
    
    reportDiv.innerHTML = formattedReport;
}

// 格式化E-value
function formatEValue(eValue) {
    if (eValue < 0.001) {
        return eValue.toExponential(2);
    }
    return eValue.toFixed(6);
}

// 显示错误
function showError(message) {
    hideAllSections();
    errorSection.style.display = 'block';
    document.getElementById('errorMessage').textContent = message;
}

// 隐藏所有区域
function hideAllSections() {
    loadingSection.style.display = 'none';
    resultSection.style.display = 'none';
    errorSection.style.display = 'none';
    const statsPanel = document.getElementById('statsPanel');
    if (statsPanel) statsPanel.style.display = 'none';
}

// 重置表单
function resetForm() {
    hideAllSections();
    fileInput.value = '';
    uploadArea.classList.remove('dragover');
}

// 切换显示所有BLAST匹配
function toggleBlastMatches() {
    const matchesList = document.getElementById('allMatchesList');
    const toggleText = document.getElementById('matchesToggleText');
    
    if (matchesList.style.display === 'none') {
        matchesList.style.display = 'block';
        toggleText.textContent = '▲ 收起匹配列表';
    } else {
        matchesList.style.display = 'none';
        const numMatches = matchesList.querySelectorAll('.blast-match-item').length;
        toggleText.textContent = `▼ 展开查看所有 ${numMatches} 个显著匹配`;
    }
}

// 存储当前分析结果（用于导出）
let currentAnalysisResult = null;

// 显示统计面板
function displayStats(result) {
    const statsPanel = document.getElementById('statsPanel');
    if (!statsPanel) return;
    
    statsPanel.style.display = 'block';
    
    // 更新统计数据
    const sequenceLength = result.sequence_info?.length || 0;
    const blastHits = result.blast_result?.alignments?.length || 0;
    const domains = result.domain_result?.domains?.length || 0;
    const pathways = (result.pathway_result?.kegg_pathways?.length || 0) + 
                    (result.pathway_result?.go_terms?.length || 0);
    
    // 动画显示数值
    animateValue('statSequenceLength', 0, sequenceLength, 1000);
    animateValue('statBlastHits', 0, blastHits, 1000);
    animateValue('statDomains', 0, domains, 1000);
    animateValue('statPathways', 0, pathways, 1000);
}

// 数值动画
function animateValue(elementId, start, end, duration) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    const startTime = performance.now();
    const isDecimal = end % 1 !== 0;
    
    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        // 使用easeOutCubic缓动函数
        const easeOutCubic = 1 - Math.pow(1 - progress, 3);
        const current = Math.floor(start + (end - start) * easeOutCubic);
        
        element.textContent = isDecimal ? current.toFixed(1) : current;
        
        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            element.textContent = isDecimal ? end.toFixed(1) : end;
        }
    }
    
    requestAnimationFrame(update);
}

// 显示结果
function displayResult(result) {
    // 保存结果用于导出
    currentAnalysisResult = result;
    
    hideAllSections();
    
    // 显示统计面板
    displayStats(result);
    
    resultSection.style.display = 'block';
    
    // 添加淡入动画
    resultSection.style.opacity = '0';
    resultSection.style.transform = 'translateY(20px)';
    
    setTimeout(() => {
        resultSection.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        resultSection.style.opacity = '1';
        resultSection.style.transform = 'translateY(0)';
    }, 50);

    // 显示序列信息
    displaySequenceInfo(result.sequence_info);

    // 显示数据可视化
    displayVisualizations(result.sequence_info);

    // 显示功能域结果
    if (result.domain_result) {
        displayDomainResult(result.domain_result, result.sequence_info);
    }

    // 显示通路分析结果
    if (result.pathway_result) {
        displayPathwayResult(result.pathway_result);
    }

    // 显示BLAST结果
    displayBlastResult(result.blast_result);

    // 显示LLM报告
    displayLLMReport(result.llm_report);

    // 滚动到结果区域
    setTimeout(() => {
        resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
}

// 复制结果
function copyResult() {
    const reportContent = document.getElementById('llmReport').textContent;
    const btn = event.target.closest('.btn-secondary');
    const originalText = btn ? btn.innerHTML : '';
    
    if (navigator.clipboard) {
        navigator.clipboard.writeText(reportContent).then(() => {
            showNotification('报告已复制到剪贴板！', 'success');
            if (btn) {
                btn.innerHTML = '<span class="btn-icon">✓</span><span>已复制</span>';
                setTimeout(() => {
                    btn.innerHTML = originalText;
                }, 2000);
            }
        }).catch(() => {
            showNotification('复制失败，请手动选择文本复制。', 'error');
        });
    } else {
        // 降级方案
        const textArea = document.createElement('textarea');
        textArea.value = reportContent;
        document.body.appendChild(textArea);
        textArea.select();
        try {
            document.execCommand('copy');
            showNotification('报告已复制到剪贴板！', 'success');
            if (btn) {
                btn.innerHTML = '<span class="btn-icon">✓</span><span>已复制</span>';
                setTimeout(() => {
                    btn.innerHTML = originalText;
                }, 2000);
            }
        } catch (err) {
            showNotification('复制失败，请手动选择文本复制。', 'error');
        }
        document.body.removeChild(textArea);
    }
}

// 显示通知
function showNotification(message, type = 'info') {
    // 移除已存在的通知
    const existing = document.querySelector('.notification');
    if (existing) {
        existing.remove();
    }
    
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    // 添加显示动画
    setTimeout(() => {
        notification.classList.add('show');
    }, 10);
    
    // 3秒后自动移除
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}

// 切换导出菜单
function toggleExportMenu() {
    const menu = document.getElementById('exportMenu');
    const isOpen = menu.classList.contains('show');
    
    if (!isOpen) {
        menu.classList.add('show');
        // 点击外部关闭菜单
        setTimeout(() => {
            document.addEventListener('click', closeExportMenu);
        }, 100);
    } else {
        closeExportMenu();
    }
}

function closeExportMenu() {
    const menu = document.getElementById('exportMenu');
    menu.classList.remove('show');
    document.removeEventListener('click', closeExportMenu);
}

// 导出报告
async function exportReport(format) {
    closeExportMenu();
    
    if (!currentAnalysisResult) {
        alert('没有可导出的分析结果');
        return;
    }
    
    try {
        // 显示加载提示
        const exportBtn = document.getElementById('exportBtn');
        const originalText = exportBtn.innerHTML;
        exportBtn.innerHTML = '<span class="btn-icon">⏳</span><span>导出中...</span>';
        exportBtn.disabled = true;
        
        // 调用导出API
        const response = await fetch(`${API_BASE_URL}/api/export`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                result: currentAnalysisResult,
                format: format
            })
        });
        
        if (!response.ok) {
            throw new Error('导出失败');
        }
        
        // 获取文件名
        const contentDisposition = response.headers.get('Content-Disposition');
        let filename = `gene_analysis.${format}`;
        if (contentDisposition) {
            const filenameMatch = contentDisposition.match(/filename="?(.+)"?/);
            if (filenameMatch) {
                filename = filenameMatch[1];
            }
        }
        
        // 下载文件
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
        
        // 恢复按钮
        exportBtn.innerHTML = originalText;
        exportBtn.disabled = false;
        
        showNotification('报告导出成功！', 'success');
        
    } catch (error) {
        console.error('导出错误:', error);
        showNotification('导出失败，请重试。', 'error');
        
        // 恢复按钮
        const exportBtn = document.getElementById('exportBtn');
        exportBtn.innerHTML = '<span class="btn-icon">💾</span><span>导出报告</span><span class="dropdown-arrow">▼</span>';
        exportBtn.disabled = false;
    }
}

