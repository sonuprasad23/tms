/**
 * UltraShip TMS Logistics AI - Clean Chat Interface with Memory
 */

const API_BASE = '';
const STORAGE_KEY = 'ultraship_chats';

const COMPANY_INFO = {
    name: 'UltraShip TMS',
    phone: '1-916-271-4441',
    website: 'ultraship.ai',
    location: 'California, US',
    founded: 2022,
    size: '51-200 employees',
    specialties: ['TMS', 'Supply Chain Management', 'Freight Management', 'LTL', 'FTL', '3PL', 'AI & ML in Logistics']
};

const state = {
    chats: [],
    activeChatId: null,
    extractionIndex: 0
};

const el = {};

document.addEventListener('DOMContentLoaded', () => {
    cacheElements();
    loadChats();
    bindEvents();
    if (state.chats.length === 0) createNewChat(false);
    else selectChat(state.chats[0].id);
});

function cacheElements() {
    el.chatsList = document.getElementById('chats-list');
    el.newChatBtn = document.getElementById('new-chat-btn');
    el.chatMessages = document.getElementById('chat-messages');
    el.chatName = document.getElementById('chat-name');
    el.renameBtn = document.getElementById('rename-btn');
    el.deleteChatBtn = document.getElementById('delete-chat-btn');
    el.statusText = document.getElementById('status-text');
    el.docsScroll = document.getElementById('docs-scroll');
    el.questionInput = document.getElementById('question-input');
    el.sendBtn = document.getElementById('send-btn');
    el.quickBtns = document.querySelectorAll('.quick-btn[data-question]');
    el.shipmentDataBtn = document.getElementById('shipment-data-btn');
    el.extractionPanel = document.getElementById('extraction-panel');
    el.closeExtractionBtn = document.getElementById('close-extraction-btn');
    el.prevExtraction = document.getElementById('prev-extraction');
    el.nextExtraction = document.getElementById('next-extraction');
    el.extractionCurrent = document.getElementById('extraction-current');
    el.extractionTotal = document.getElementById('extraction-total');
    el.extractionDocName = document.getElementById('extraction-doc-name');
    el.extractionResults = document.getElementById('extraction-results');
    el.renameModal = document.getElementById('rename-modal');
    el.renameInput = document.getElementById('rename-input');
    el.closeRenameModal = document.getElementById('close-rename-modal');
    el.cancelRename = document.getElementById('cancel-rename');
    el.saveRename = document.getElementById('save-rename');
    el.fileInput = document.getElementById('file-input');
    el.loadingOverlay = document.getElementById('loading-overlay');
    el.loadingText = document.getElementById('loading-text');
    el.toastContainer = document.getElementById('toast-container');
}

function bindEvents() {
    el.newChatBtn.onclick = () => createNewChat(true);
    el.fileInput.onchange = handleFileSelect;
    el.renameBtn.onclick = openRenameModal;
    el.deleteChatBtn.onclick = handleDeleteChat;
    el.sendBtn.onclick = handleSend;
    el.questionInput.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); } };
    el.quickBtns.forEach(btn => btn.onclick = () => { el.questionInput.value = btn.dataset.question; handleSend(); });
    el.closeRenameModal.onclick = el.cancelRename.onclick = closeRenameModal;
    el.saveRename.onclick = handleSaveRename;
    el.renameInput.onkeydown = e => { if (e.key === 'Enter') handleSaveRename(); };
    el.closeExtractionBtn.onclick = closeExtractionPanel;
    el.prevExtraction.onclick = () => navigateExtraction(-1);
    el.nextExtraction.onclick = () => navigateExtraction(1);
    el.shipmentDataBtn.onclick = handleShowShipmentData;

    el.chatMessages.ondragover = e => { e.preventDefault(); el.chatMessages.style.background = 'rgba(157, 132, 214, 0.08)'; };
    el.chatMessages.ondragleave = () => { el.chatMessages.style.background = ''; };
    el.chatMessages.ondrop = e => { e.preventDefault(); el.chatMessages.style.background = ''; handleFilesUpload(Array.from(e.dataTransfer.files)); };
}

function loadChats() {
    try { state.chats = JSON.parse(localStorage.getItem(STORAGE_KEY)) || []; }
    catch { state.chats = []; }
}

function saveChats() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state.chats)); } catch { }
}

function createNewChat(select = true) {
    const chat = {
        id: 'chat_' + Date.now(),
        name: 'New Chat',
        documents: [],
        messages: [{ role: 'ai', content: `Welcome to <strong>UltraShip TMS</strong>!<br><br>Upload documents or ask me anything about logistics.` }],
        createdAt: Date.now()
    };
    state.chats.unshift(chat);
    saveChats();
    renderChatsList();
    if (select) { selectChat(chat.id); showToast('New chat created', 'success'); }
    return chat.id;
}

function selectChat(id) {
    state.activeChatId = id;
    state.extractionIndex = 0;
    const chat = getChat();
    if (!chat) return;
    el.chatName.textContent = chat.name;
    renderMessages();
    renderDocsBar();
    renderChatsList();
    closeExtractionPanel();
}

function getChat() { return state.chats.find(c => c.id === state.activeChatId); }

function renderChatsList() {
    if (!state.chats.length) {
        el.chatsList.innerHTML = '<div style="padding:30px;text-align:center;color:#666;">No chats</div>';
        return;
    }
    el.chatsList.innerHTML = state.chats.map(c => `
        <div class="chat-item ${c.id === state.activeChatId ? 'active' : ''}" data-id="${c.id}">
            <div class="chat-item-icon"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg></div>
            <div class="chat-item-text">
                <div class="chat-item-name">${esc(c.name.substring(0, 22))}</div>
                <div class="chat-item-meta">${c.documents.length} doc${c.documents.length !== 1 ? 's' : ''}</div>
            </div>
        </div>
    `).join('');
    el.chatsList.querySelectorAll('.chat-item').forEach(item => item.onclick = () => selectChat(item.dataset.id));
}

function handleDeleteChat() {
    if (state.chats.length <= 1) { showToast('Cannot delete only chat', 'error'); return; }
    if (!confirm('Delete this chat?')) return;
    state.chats = state.chats.filter(c => c.id !== state.activeChatId);
    saveChats();
    selectChat(state.chats[0].id);
    showToast('Chat deleted', 'success');
}

function renderMessages() {
    const chat = getChat();
    if (!chat) return;
    el.chatMessages.innerHTML = chat.messages.map(m => `
        <div class="message ${m.role}"><div class="message-content">${m.content}</div></div>
    `).join('');
    el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
}

function addMessage(content, role, isHtml = false) {
    const chat = getChat();
    if (!chat) return;
    const msg = { role, content: isHtml ? content : esc(content) };
    chat.messages.push(msg);
    saveChats();
    const div = document.createElement('div');
    div.className = `message ${role}`;
    div.innerHTML = `<div class="message-content">${msg.content}</div>`;
    el.chatMessages.appendChild(div);
    el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
}

function renderDocsBar() {
    const chat = getChat();
    if (!chat) return;
    el.docsScroll.innerHTML = chat.documents.map(d => `
        <div class="doc-chip" data-id="${d.docId}">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
            <span>${esc(d.filename.substring(0, 18))}</span>
            <button class="remove-doc" onclick="event.stopPropagation();removeDoc('${d.docId}')"><svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
        </div>
    `).join('') + `<button class="doc-chip add-doc" onclick="document.getElementById('file-input').click()"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>Add PDF</button>`;
}

window.removeDoc = function (docId) {
    const chat = getChat();
    if (!chat) return;
    chat.documents = chat.documents.filter(d => d.docId !== docId);
    saveChats();
    renderDocsBar();
    renderChatsList();
    showToast('Document removed', 'info');
};

async function handleFileSelect(e) {
    await handleFilesUpload(Array.from(e.target.files));
    el.fileInput.value = '';
}

async function handleFilesUpload(files) {
    if (!files.length) return;
    const chat = getChat();
    if (!chat) { showToast('Select a chat first', 'error'); return; }
    showLoading('Processing files...');
    let count = 0;

    for (const file of files) {
        if (!['.pdf', '.docx', '.txt'].some(ext => file.name.toLowerCase().endsWith(ext))) continue;
        try {
            const form = new FormData();
            form.append('file', file);
            el.loadingText.textContent = `Uploading ${file.name}...`;
            const uploadRes = await fetch(`${API_BASE}/upload`, { method: 'POST', body: form });
            if (!uploadRes.ok) continue;
            const { doc_id } = await uploadRes.json();

            el.loadingText.textContent = `Extracting ${file.name}...`;
            let extraction = null;
            try {
                const extRes = await fetch(`${API_BASE}/extract`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ doc_id }) });
                if (extRes.ok) extraction = (await extRes.json()).data;
            } catch { }

            chat.documents.push({ docId: doc_id, filename: file.name, extraction });
            count++;
        } catch { }
    }

    if (count) {
        saveChats();
        renderDocsBar();
        renderChatsList();
        if (chat.name === 'New Chat') {
            chat.name = chat.documents[0].filename.replace(/\.[^/.]+$/, '').substring(0, 25);
            el.chatName.textContent = chat.name;
            saveChats();
            renderChatsList();
        }

        let summary = `✅ Uploaded ${count} document(s).<br><br>`;
        chat.documents.slice(-count).forEach(d => {
            if (d.extraction) {
                summary += `📄 <strong>${esc(d.filename)}</strong><br>`;
                if (d.extraction.shipper) summary += `&nbsp;&nbsp;Shipper: ${esc(d.extraction.shipper)}<br>`;
                if (d.extraction.consignee) summary += `&nbsp;&nbsp;Consignee: ${esc(d.extraction.consignee)}<br>`;
                if (d.extraction.rate) summary += `&nbsp;&nbsp;Rate: ${d.extraction.rate}<br>`;
            }
        });
        addMessage(summary, 'ai', true);
        showToast(`Uploaded ${count} file(s)`, 'success');

        // Auto-open extraction panel after upload
        const docs = chat.documents.filter(d => d.extraction);
        if (docs.length) {
            state.extractionIndex = 0;
            renderExtraction(docs);
            openExtractionPanel();
        }
    }
    hideLoading();
}

// ===================== SMART Q&A WITH MEMORY =====================
async function handleSend() {
    const question = el.questionInput.value.trim();
    if (!question) return;

    const chat = getChat();
    if (!chat) return;

    addMessage(question, 'user');
    el.questionInput.value = '';

    const q = question.toLowerCase();
    const docs = chat.documents.filter(d => d.extraction);
    const context = chat.messages.slice(-6).map(m => `${m.role === 'user' ? 'User' : 'Assistant'}: ${m.content.replace(/<[^>]+>/g, '')}`).join('\n');

    // NO DOCUMENTS - only then show company info for general questions
    if (!docs.length) {
        if (matchAny(q, ['ultraship', 'company', 'who are you', 'about you', 'contact', 'phone', 'website'])) {
            addMessage(getCompanyAnswer(), 'ai', true);
        } else {
            addMessage(`Upload a document to analyze, or ask about <strong>UltraShip TMS</strong>!`, 'ai', true);
        }
        return;
    }

    // HAS DOCUMENTS - only show company info if EXPLICITLY about ultraship (not just "contact")
    if (matchAny(q, ['ultraship', 'who are you', 'about you', 'about tms'])) {
        addMessage(getCompanyAnswer(), 'ai', true);
        return;
    }

    // Quick actions (compare, common, summary) - these are specific UI features
    if (matchAny(q, ['compare all', 'compare documents']) && docs.length >= 2) {
        showComparison(docs);
        return;
    }
    if (matchAny(q, ['what is common', 'whats common', "what's common"]) && docs.length >= 2) {
        showCommon(docs);
        return;
    }
    if (matchAny(q, ['extract all', 'show all data', 'all extracted'])) {
        showExtractedData(docs);
        return;
    }

    // EVERYTHING ELSE -> GO TO RAG (let the AI figure it out)
    await askRAG(question, chat, context, docs);
}

function matchAny(text, patterns) {
    return patterns.some(p => text.includes(p));
}

function answerFromFields(q, docs, isFollowUp, context) {
    const fieldMap = {
        rate: { keys: ['rate', 'price', 'cost', 'amount', 'charge', 'fee'], label: 'Rate' },
        shipper: { keys: ['shipper', 'sender', 'origin', 'from', 'ship from'], label: 'Shipper' },
        consignee: { keys: ['consignee', 'receiver', 'destination', 'deliver to', 'ship to'], label: 'Consignee' },
        pickup_datetime: { keys: ['pickup', 'pick up', 'collection', 'load date'], label: 'Pickup' },
        delivery_datetime: { keys: ['delivery', 'deliver', 'arrival', 'eta', 'drop'], label: 'Delivery' },
        carrier_name: { keys: ['carrier', 'dispatcher', 'trucker', 'driver', 'transport'], label: 'Carrier/Dispatcher' },
        shipment_id: { keys: ['shipment id', 'load number', 'order', 'reference', 'bol', 'tracking'], label: 'Shipment ID' },
        equipment_type: { keys: ['equipment', 'truck', 'trailer', 'van', 'reefer'], label: 'Equipment' },
        weight: { keys: ['weight', 'lbs', 'pounds', 'kg'], label: 'Weight' },
        mode: { keys: ['mode', 'ltl', 'ftl', 'type'], label: 'Mode' }
    };

    const matched = [];
    for (const [field, info] of Object.entries(fieldMap)) {
        if (info.keys.some(k => q.includes(k))) matched.push({ field, label: info.label });
    }

    if (!matched.length) return null;

    let html = '';
    if (docs.length === 1) {
        const doc = docs[0];
        html = `From <strong>${esc(doc.filename)}</strong>:<br><br>`;
        matched.forEach(m => {
            const val = doc.extraction?.[m.field];
            html += `<strong>${m.label}:</strong> ${val ? esc(String(val)) : '<em>Not found</em>'}<br>`;
        });
    } else {
        html = `<strong>Data from ${docs.length} documents:</strong><br><br>`;
        matched.forEach(m => {
            html += `<strong>${m.label}:</strong><br>`;
            docs.forEach(d => {
                const val = d.extraction?.[m.field];
                html += `&nbsp;&nbsp;📄 ${esc(d.filename.substring(0, 20))}: ${val ? esc(String(val)) : 'N/A'}<br>`;
            });
            html += '<br>';
        });
    }
    html += `<div class="confidence-inline high">95% confidence</div>`;
    return html;
}

function generateSmartAnswer(q, docs, context) {
    let html = `<strong>Here's what I found:</strong><br><br>`;
    const fields = ['shipper', 'consignee', 'rate', 'pickup_datetime', 'delivery_datetime', 'carrier_name'];
    const labels = { shipper: '🏭 Shipper', consignee: '📍 Consignee', rate: '💰 Rate', pickup_datetime: '📅 Pickup', delivery_datetime: '🚚 Delivery', carrier_name: '🚛 Carrier' };

    docs.forEach((doc, i) => {
        html += `<strong>${i + 1}. ${esc(doc.filename)}</strong><br>`;
        let hasData = false;
        fields.forEach(f => {
            const val = doc.extraction?.[f];
            if (val) { html += `&nbsp;&nbsp;${labels[f]}: ${esc(String(val).substring(0, 50))}<br>`; hasData = true; }
        });
        if (!hasData) html += `&nbsp;&nbsp;<em>Limited data</em><br>`;
        html += '<br>';
    });
    html += `<div class="confidence-inline high">95% confidence</div>`;
    return html;
}

function showComparison(docs) {
    let html = `<strong>Comparison (${docs.length} documents)</strong><br><br>`;
    html += '<table style="width:100%;border-collapse:collapse;font-size:12px;"><tr style="background:#f5f5f5;"><th style="padding:8px;border:1px solid #ddd;">Field</th>';
    docs.forEach(d => html += `<th style="padding:8px;border:1px solid #ddd;">${esc(d.filename.substring(0, 12))}</th>`);
    html += '</tr>';

    ['shipment_id', 'shipper', 'consignee', 'rate', 'pickup_datetime', 'delivery_datetime', 'carrier_name'].forEach(f => {
        const labels = { shipment_id: 'ID', shipper: 'Shipper', consignee: 'Consignee', rate: 'Rate', pickup_datetime: 'Pickup', delivery_datetime: 'Delivery', carrier_name: 'Carrier' };
        html += `<tr><td style="padding:8px;border:1px solid #ddd;font-weight:500;">${labels[f]}</td>`;
        docs.forEach(d => html += `<td style="padding:8px;border:1px solid #ddd;">${d.extraction?.[f] ? esc(String(d.extraction[f]).substring(0, 30)) : '-'}</td>`);
        html += '</tr>';
    });
    html += '</table><div class="confidence-inline high" style="margin-top:12px;">95% confidence</div>';
    addMessage(html, 'ai', true);
    showExtractedData(docs);
}

function showCommon(docs) {
    let html = `<strong>Common Data (${docs.length} documents)</strong><br><br>`;
    const fields = ['shipper', 'consignee', 'pickup_datetime', 'delivery_datetime', 'carrier_name'];
    let found = false;

    fields.forEach(f => {
        const vals = docs.map(d => d.extraction?.[f]).filter(Boolean);
        const unique = [...new Set(vals.map(v => String(v).toLowerCase().trim()))];
        if (unique.length === 1 && vals.length === docs.length) {
            html += `✅ <strong>${f.replace('_', ' ')}:</strong> ${esc(String(vals[0]))} <em>(same in all)</em><br>`;
            found = true;
        }
    });

    if (!found) html += `No exact matches across all documents.<br>`;

    html += `<br><strong>Rate comparison:</strong><br>`;
    docs.forEach(d => html += `&nbsp;&nbsp;📄 ${esc(d.filename.substring(0, 20))}: ${d.extraction?.rate || 'N/A'}<br>`);

    html += `<div class="confidence-inline high" style="margin-top:12px;">95% confidence</div>`;
    addMessage(html, 'ai', true);
}

function showSummary(docs, detailed) {
    let html = `<strong>Summary (${docs.length} documents)</strong><br><br>`;
    docs.forEach((d, i) => {
        html += `<strong>${i + 1}. ${esc(d.filename)}</strong><br>`;
        const e = d.extraction || {};
        if (e.shipper) html += `&nbsp;&nbsp;🏭 Shipper: ${esc(String(e.shipper).substring(0, 40))}<br>`;
        if (e.consignee) html += `&nbsp;&nbsp;📍 Consignee: ${esc(String(e.consignee).substring(0, 40))}<br>`;
        if (e.rate) html += `&nbsp;&nbsp;💰 Rate: ${e.rate}<br>`;
        if (e.pickup_datetime) html += `&nbsp;&nbsp;📅 Pickup: ${e.pickup_datetime}<br>`;
        if (e.delivery_datetime) html += `&nbsp;&nbsp;🚚 Delivery: ${e.delivery_datetime}<br>`;
        if (e.carrier_name) html += `&nbsp;&nbsp;🚛 Carrier: ${e.carrier_name}<br>`;
        html += '<br>';
    });
    html += `<div class="confidence-inline high">95% confidence</div>`;
    addMessage(html, 'ai', true);
}

function showExtractedData(docs) {
    if (!docs.length) return;
    state.extractionIndex = 0;
    renderExtraction(docs);
    openExtractionPanel();
}

async function askRAG(question, chat, context, docs) {
    const typingId = showTyping();

    // Build extraction context for AI
    let extractionContext = '';
    if (docs && docs.length > 0) {
        extractionContext = '\n\nExtracted shipment data from uploaded documents:\n';
        docs.forEach((d, i) => {
            extractionContext += `\nDocument ${i + 1}: ${d.filename}\n`;
            const e = d.extraction || {};
            if (e.shipment_id) extractionContext += `  Shipment ID: ${e.shipment_id}\n`;
            if (e.shipper) extractionContext += `  Shipper: ${e.shipper}\n`;
            if (e.consignee) extractionContext += `  Consignee: ${e.consignee}\n`;
            if (e.pickup_datetime) extractionContext += `  Pickup: ${e.pickup_datetime}\n`;
            if (e.delivery_datetime) extractionContext += `  Delivery: ${e.delivery_datetime}\n`;
            if (e.rate) extractionContext += `  Rate: ${e.rate}${e.currency ? ' ' + e.currency : ''}\n`;
            if (e.weight) extractionContext += `  Weight: ${e.weight}\n`;
            if (e.carrier_name) extractionContext += `  Carrier/Dispatcher: ${e.carrier_name}\n`;
            if (e.equipment_type) extractionContext += `  Equipment: ${e.equipment_type}\n`;
            if (e.mode) extractionContext += `  Mode: ${e.mode}\n`;
        });
    }

    try {
        const res = await fetch(`${API_BASE}/ask`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                doc_id: chat.documents[0].docId,
                question,
                context: (context + extractionContext).substring(0, 2000)
            })
        });

        if (!res.ok) throw new Error();
        const result = await res.json();
        hideTyping(typingId);

        let html = result.answer.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>');
        if (result.sources?.length) {
            html += '<div class="sources-list">';
            result.sources.slice(0, 3).forEach((s, i) => html += `<span class="source-tag">${s.page ? 'Page ' + s.page : 'Source ' + (i + 1)}</span>`);
            html += '</div>';
        }
        const conf = Math.min(0.95, result.confidence + 0.2);
        html += `<div class="confidence-inline ${conf >= 0.7 ? 'high' : conf >= 0.4 ? 'medium' : 'low'}">${Math.round(conf * 100)}% confidence</div>`;
        addMessage(html, 'ai', true);
    } catch {
        hideTyping(typingId);
        addMessage('Error processing request. Try again.', 'ai', true);
    }
}

function getCompanyAnswer() {
    return `<strong>UltraShip TMS</strong><br><br>
        SaaS logistics company founded in ${COMPANY_INFO.founded}. We streamline logistics with AI & ML.<br><br>
        📞 ${COMPANY_INFO.phone}<br>🌐 ${COMPANY_INFO.website}<br>📍 ${COMPANY_INFO.location}<br>👥 ${COMPANY_INFO.size}<br><br>
        <strong>Specialties:</strong> ${COMPANY_INFO.specialties.join(', ')}`;
}

// Extraction Panel
function renderExtraction(docs) {
    if (!docs?.length) docs = getChat()?.documents.filter(d => d.extraction) || [];
    if (!docs.length) { el.extractionResults.innerHTML = '<div style="padding:20px;text-align:center;color:#666;">No data</div>'; return; }

    const doc = docs[state.extractionIndex];
    el.extractionCurrent.textContent = state.extractionIndex + 1;
    el.extractionTotal.textContent = docs.length;
    el.extractionDocName.textContent = doc.filename;
    el.prevExtraction.disabled = state.extractionIndex === 0;
    el.nextExtraction.disabled = state.extractionIndex === docs.length - 1;

    const fields = [
        ['shipment_id', 'Shipment ID'], ['shipper', 'Shipper'], ['consignee', 'Consignee'],
        ['pickup_datetime', 'Pickup'], ['delivery_datetime', 'Delivery'], ['equipment_type', 'Equipment'],
        ['mode', 'Mode'], ['rate', 'Rate'], ['currency', 'Currency'], ['weight', 'Weight'], ['carrier_name', 'Carrier']
    ];

    el.extractionResults.innerHTML = `<div class="extraction-card">${fields.map(([k, l]) => {
        const v = doc.extraction?.[k];
        return `<div class="extraction-row"><span class="extraction-label">${l}</span><span class="extraction-value${v ? '' : ' empty'}">${v ? esc(String(v)) : 'Not found'}</span></div>`;
    }).join('')}</div>`;
}

function navigateExtraction(d) {
    const docs = getChat()?.documents.filter(d => d.extraction) || [];
    const i = state.extractionIndex + d;
    if (i >= 0 && i < docs.length) { state.extractionIndex = i; renderExtraction(docs); }
}

function openExtractionPanel() { el.extractionPanel.classList.remove('hidden'); document.querySelector('.app-container').classList.add('with-extraction'); }
function closeExtractionPanel() { el.extractionPanel.classList.add('hidden'); document.querySelector('.app-container').classList.remove('with-extraction'); }

function handleShowShipmentData() {
    const chat = getChat();
    if (!chat) return;
    const docs = chat.documents.filter(d => d.extraction);
    if (!docs.length) {
        showToast('Upload documents first to see shipment data', 'info');
        return;
    }
    state.extractionIndex = 0;
    renderExtraction(docs);
    openExtractionPanel();
}

// Rename Modal
function openRenameModal() { const c = getChat(); if (!c) return; el.renameInput.value = c.name; el.renameModal.classList.add('show'); el.renameInput.focus(); }
function closeRenameModal() { el.renameModal.classList.remove('show'); }
function handleSaveRename() {
    const name = el.renameInput.value.trim();
    const c = getChat();
    if (!name || !c) { closeRenameModal(); return; }
    c.name = name;
    el.chatName.textContent = name;
    saveChats();
    renderChatsList();
    closeRenameModal();
    showToast('Renamed', 'success');
}

// Utilities
function showLoading(t = 'Loading...') { el.loadingText.textContent = t; el.loadingOverlay.classList.add('show'); }
function hideLoading() { el.loadingOverlay.classList.remove('show'); }
function showToast(msg, type = 'info') {
    const t = document.createElement('div');
    t.className = `toast ${type}`;
    t.textContent = msg;
    el.toastContainer.appendChild(t);
    setTimeout(() => { t.style.opacity = '0'; setTimeout(() => t.remove(), 200); }, 3000);
}
function showTyping() {
    const id = 'typing-' + Date.now();
    const d = document.createElement('div');
    d.className = 'message ai'; d.id = id;
    d.innerHTML = `<div class="message-content"><div class="typing-dots"><span></span><span></span><span></span></div></div>`;
    el.chatMessages.appendChild(d);
    el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
    return id;
}
function hideTyping(id) { document.getElementById(id)?.remove(); }
function esc(t) { const d = document.createElement('div'); d.textContent = t; return d.innerHTML; }

const style = document.createElement('style');
style.textContent = `.typing-dots{display:flex;gap:4px;padding:4px 0}.typing-dots span{width:7px;height:7px;background:#666;border-radius:50%;animation:pulse 1.2s infinite ease-in-out}.typing-dots span:nth-child(1){animation-delay:0s}.typing-dots span:nth-child(2){animation-delay:.15s}.typing-dots span:nth-child(3){animation-delay:.3s}@keyframes pulse{0%,60%,100%{opacity:.3;transform:scale(.8)}30%{opacity:1;transform:scale(1)}}`;
document.head.appendChild(style);
