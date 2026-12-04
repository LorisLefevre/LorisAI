document.addEventListener("DOMContentLoaded", () => {
    const codeForm = document.getElementById("codeForm");
    const codeInput = document.getElementById("codeInput");
    const chatBox = document.getElementById("codeChatBox");
    const headerTitle = document.getElementById("currentConvoHeaderTitle");
    const codeModelSelector = document.getElementById("codeModelSelector");


    // --- GESTION DES MENUS DÉROULANTS (ESPACES & COMPTE) ---
    const profileMenuBtn = document.getElementById("profileMenuBtn");
    const profileDropdownContent = document.getElementById("profileDropdownContent");
    const spacesMenuBtn = document.getElementById("spacesMenuBtn");
    const spacesDropdownContent = document.getElementById("spacesDropdownContent");

    if (profileMenuBtn && profileDropdownContent) {
        profileMenuBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            const isVisible = profileDropdownContent.style.display === "flex";
            if (spacesDropdownContent) spacesDropdownContent.style.display = "none";
            profileDropdownContent.style.display = isVisible ? "none" : "flex";
        });
    }

    if (spacesMenuBtn && spacesDropdownContent) {
        spacesMenuBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            const isVisible = spacesDropdownContent.style.display === "flex";
            if (profileDropdownContent) profileDropdownContent.style.display = "none";
            spacesDropdownContent.style.display = isVisible ? "none" : "flex";
        });
    }

    document.addEventListener("click", () => {
        if (profileDropdownContent) profileDropdownContent.style.display = "none";
        if (spacesDropdownContent) spacesDropdownContent.style.display = "none";
    });



    // Éléments Sidebar
    const sidebar = document.getElementById("sidebar");
    const toggleSidebarBtn = document.getElementById("toggleSidebarBtn");
    const closeSidebarBtn = document.getElementById("closeSidebarBtn");
    const sidebarOverlay = document.getElementById("sidebarOverlay");
    const convoList = document.getElementById("convoList");
    const newChatBtn = document.getElementById("newChatBtn");

    const appLayout = document.getElementById("appLayout");
    const USER_PRENOM = appLayout ? (appLayout.dataset.user || "Loris") : "Loris";

    let conversations = [];
    let currentConvoId = null;

    // --- FORMATAGE RENDU CODE ---
    function escapeHtml(text) {
        return (text || "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
    }

    function renderMarkdown(text) {
        let html = (text || "").replace(/```([a-zA-Z0-9_\-]+)?\n([\s\S]*?)```/g, (match, lang, code) => {
            return `<pre><code>${escapeHtml(code.trim())}</code></pre>`;
        });
        html = html.replace(/\n/g, "<br>");
        return html;
    }

    // --- GESTION SIDEBAR ---
    function toggleSidebar() {
        if (window.innerWidth <= 768) {
            const isOpen = sidebar.classList.contains("open");
            if (isOpen) {
                sidebar.classList.remove("open");
                if (sidebarOverlay) sidebarOverlay.classList.remove("active");
            } else {
                sidebar.classList.add("open");
                if (sidebarOverlay) sidebarOverlay.classList.add("active");
            }
        } else {
            sidebar.classList.toggle("collapsed");
        }
    }

    function closeSidebar() {
        if (window.innerWidth <= 768) {
            sidebar.classList.remove("open");
            if (sidebarOverlay) sidebarOverlay.classList.remove("active");
        } else {
            sidebar.classList.add("collapsed");
        }
    }

    if (toggleSidebarBtn) toggleSidebarBtn.addEventListener("click", toggleSidebar);
    if (closeSidebarBtn) closeSidebarBtn.addEventListener("click", closeSidebar);
    if (sidebarOverlay) sidebarOverlay.addEventListener("click", closeSidebar);
    if (newChatBtn) newChatBtn.addEventListener("click", () => createNewConversation());

    // --- GESTION DES SESSIONS VIA L'API MYSQL (type=coding) ---
    async function loadConversations() {
        try {
            const res = await fetch("/api/conversations?type=coding");
            if (res.ok) {
                conversations = await res.json();
            } else {
                conversations = [];
            }
        } catch (err) {
            console.error("Erreur récupération conversations de code :", err);
            conversations = [];
        }

        if (!conversations || conversations.length === 0) {
            createNewConversation();
        } else {
            currentConvoId = conversations[0].id;
            renderSidebar();
            renderCurrentChat();
        }
    }

    function saveConversations() {
        fetch("/api/conversations?type=coding", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(conversations)
        }).catch(err => console.error("Erreur sauvegarde MySQL code :", err));
    }

    function getCurrentConvo() {
        return conversations.find(c => c.id === currentConvoId);
    }

    function createNewConversation() {
        const newId = 'code_convo_' + Date.now();
        const welcomeText = `Bonjour ${USER_PRENOM} ! Je suis LorisAI Coding. Décris le script, la classe ou le serveur que tu souhaites créer.`;

        const newConvo = {
            id: newId,
            title: "Nouveau script",
            messages: [
                {
                    sender: 'ai',
                    text: welcomeText,
                    versions: [welcomeText],
                    currentIndex: 0,
                    promptSource: null
                }
            ]
        };

        conversations.unshift(newConvo);
        currentConvoId = newId;
        saveConversations();
        renderSidebar();
        renderCurrentChat();
        closeSidebar();
    }

    function selectConversation(id) {
        currentConvoId = id;
        renderSidebar();
        renderCurrentChat();
        closeSidebar();
    }

    function renameConversation(id, e) {
        e.stopPropagation();
        const convo = conversations.find(c => c.id === id);
        if (!convo) return;
        const newTitle = prompt("Renommer le projet de code :", convo.title);
        if (newTitle && newTitle.trim()) {
            convo.title = newTitle.trim();
            saveConversations();
            renderSidebar();
            if (currentConvoId === id && headerTitle) {
                headerTitle.textContent = convo.title;
            }
        }
    }

    async function deleteConversation(id, e) {
        e.stopPropagation();
        if (conversations.length <= 1) {
            alert("Vous devez conserver au moins un projet.");
            return;
        }
        if (!confirm("Voulez-vous vraiment supprimer cet échange ?")) return;

        fetch(`/api/conversations/${encodeURIComponent(id)}`, { method: "DELETE" })
            .catch(err => console.error("Erreur suppression MySQL :", err));

        conversations = conversations.filter(c => c.id !== id);
        if (currentConvoId === id) {
            currentConvoId = conversations[0].id;
        }
        renderSidebar();
        renderCurrentChat();
    }

    function renderSidebar() {
        convoList.innerHTML = '';
        conversations.forEach(convo => {
            const item = document.createElement('div');
            item.className = 'convo-item' + (convo.id === currentConvoId ? ' active' : '');
            item.onclick = () => selectConversation(convo.id);

            item.innerHTML = `
                <span class="convo-title" title="${convo.title}">💻 ${convo.title}</span>
                <div class="convo-actions">
                    <button type="button" class="btn-convo-action edit-btn" title="Renommer">✏️</button>
                    <button type="button" class="btn-convo-action del-btn" title="Supprimer">🗑️</button>
                </div>
            `;

            item.querySelector('.edit-btn').onclick = (e) => renameConversation(convo.id, e);
            item.querySelector('.del-btn').onclick = (e) => deleteConversation(convo.id, e);

            convoList.appendChild(item);
        });
    }

    // --- RÉGÉNÉRATION AVEC RÉCUPÉRATION DYNAMIQUE DU MODÈLE ---
    async function handleRegenerate(msgObj, bubbleEl) {
        if (!msgObj.promptSource) return;

        const reloadBtn = bubbleEl.querySelector('.reload-btn');
        const textContainer = bubbleEl.querySelector('.ai-content-text');
        if (reloadBtn) reloadBtn.disabled = true;

        const prevHTML = textContainer.innerHTML;
        textContainer.innerHTML = "<em>Régénération du code en cours...</em>";

        const currentTier = codeModelSelector ? codeModelSelector.value : "medium";

        try {
            const res = await fetch("/api/coding", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    prompt: msgObj.promptSource,
                    model_tier: currentTier
                })
            });

            if (!res.ok) throw new Error("Erreur serveur");
            const data = await res.json();
            const newReply = data.reply || "Erreur lors de la génération du code.";

            if (!msgObj.versions) {
                msgObj.versions = [msgObj.text];
                msgObj.currentIndex = 0;
            }

            msgObj.versions.push(newReply);
            msgObj.currentIndex = msgObj.versions.length - 1;
            msgObj.text = newReply;

            saveConversations();
            renderCurrentChat();
        } catch (err) {
            textContainer.innerHTML = prevHTML;
            if (reloadBtn) reloadBtn.disabled = false;
            alert("Erreur lors de la régénération du code.");
        }
    }

    function switchVersion(msgObj, delta) {
        if (!msgObj.versions) return;
        const target = msgObj.currentIndex + delta;
        if (target >= 0 && target < msgObj.versions.length) {
            msgObj.currentIndex = target;
            msgObj.text = msgObj.versions[target];
            saveConversations();
            renderCurrentChat();
        }
    }

    function renderCurrentChat() {
        const convo = getCurrentConvo();
        if (!convo) return;

        if (headerTitle) headerTitle.textContent = convo.title;
        chatBox.innerHTML = '';

        convo.messages.forEach((msg, index) => {
            const bubble = document.createElement("div");
            const isUser = msg.sender === 'user';
            bubble.className = `message-bubble ${isUser ? "user-bubble" : "bot-bubble"}`;

            if (isUser) {
                bubble.innerHTML = `<strong>Moi :</strong><br>${escapeHtml(msg.text)}`;
            } else {
                if (!msg.versions) {
                    msg.versions = [msg.text];
                    msg.currentIndex = 0;
                }

                if (!msg.promptSource && index > 0 && convo.messages[index - 1].sender === 'user') {
                    msg.promptSource = convo.messages[index - 1].text;
                }

                const currentText = msg.versions[msg.currentIndex] || msg.text;
                const hasVersions = msg.versions.length > 1;

                bubble.innerHTML = `
                    <strong>LorisAI [Code] :</strong><br>
                    <div class="ai-content-text">${renderMarkdown(currentText)}</div>
                    ${msg.promptSource ? `
                    <div class="bubble-actions" style="margin-top: 8px; display: flex; align-items: center; gap: 8px; font-size: 0.85em;">
                        <button type="button" class="btn btn-secondary reload-btn" title="Régénérer cette réponse" style="padding: 2px 8px; cursor: pointer;">
                            🔄 Régénérer
                        </button>
                        ${hasVersions ? `
                        <div class="version-nav" style="display: flex; align-items: center; gap: 4px;">
                            <button type="button" class="btn-prev" ${msg.currentIndex === 0 ? 'disabled' : ''}>◀</button>
                            <span>${msg.currentIndex + 1}/${msg.versions.length}</span>
                            <button type="button" class="btn-next" ${msg.currentIndex === msg.versions.length - 1 ? 'disabled' : ''}>▶</button>
                        </div>
                        ` : ''}
                    </div>
                    ` : ''}
                `;

                const reloadBtn = bubble.querySelector('.reload-btn');
                if (reloadBtn) reloadBtn.onclick = () => handleRegenerate(msg, bubble);

                const prevBtn = bubble.querySelector('.btn-prev');
                if (prevBtn) prevBtn.onclick = () => switchVersion(msg, -1);

                const nextBtn = bubble.querySelector('.btn-next');
                if (nextBtn) nextBtn.onclick = () => switchVersion(msg, 1);
            }

            chatBox.appendChild(bubble);
        });

        chatBox.scrollTop = chatBox.scrollHeight;
    }

    // --- SOUMISSION DU FORMULAIRE ET CHRONOMÈTRE ACTIF ---
    codeForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const text = codeInput.value.trim();
        if (!text) return;

        const convo = getCurrentConvo();
        if (!convo) return;

        if (convo.messages.length <= 1) {
            convo.title = text.length > 25 ? text.substring(0, 22) + "..." : text;
            renderSidebar();
        }

        convo.messages.push({ sender: 'user', text: text });
        saveConversations();
        renderCurrentChat();
        codeInput.value = "";

        const selectedTier = codeModelSelector ? codeModelSelector.value : "medium";
        const tierLabels = { small: "1.5B", medium: "3B", big: "7B", cloud: "Cloud" };

        // Bulle d'attente avec chronomètre précis
        const loadingBubble = document.createElement("div");
        loadingBubble.className = "message-bubble bot-bubble";
        loadingBubble.innerHTML = `
            <div style="display: flex; align-items: center; gap: 10px;">
                <span class="spinner" style="display:inline-block; width:14px; height:14px; border:2px solid #ccc; border-top-color:#0284c7; border-radius:50%; animation: spin 0.8s linear infinite;"></span>
                <span><strong>LorisAI [Code - ${tierLabels[selectedTier] || "3B"}]</strong> génère le script...</span>
            </div>
            <div style="margin-top: 6px; font-size: 0.85em; color: #94a3b8;">
                Temps d'exécution : <strong id="timerElapsed" style="color: #38bdf8;">0</strong>s
            </div>
        `;
        chatBox.appendChild(loadingBubble);
        chatBox.scrollTop = chatBox.scrollHeight;

        let elapsed = 0;
        const timerInterval = setInterval(() => {
            elapsed++;
            const timerEl = loadingBubble.querySelector("#timerElapsed");
            if (timerEl) timerEl.textContent = elapsed;
        }, 1000);

        try {
            const res = await fetch("/api/coding", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    prompt: text,
                    model_tier: selectedTier
                })
            });

            clearInterval(timerInterval);
            if (!res.ok) throw new Error("Erreur serveur");
            const data = await res.json();

            if (chatBox.contains(loadingBubble)) chatBox.removeChild(loadingBubble);

            const aiReply = data.reply || "Aucune réponse reçue.";
            convo.messages.push({
                sender: 'ai',
                text: aiReply,
                versions: [aiReply],
                currentIndex: 0,
                promptSource: text,
                generationTime: elapsed
            });

            saveConversations();
            renderCurrentChat();
        } catch (err) {
            clearInterval(timerInterval);
            if (chatBox.contains(loadingBubble)) chatBox.removeChild(loadingBubble);
            convo.messages.push({
                sender: 'ai',
                text: "Erreur de communication avec le moteur de code local.",
                versions: ["Erreur de communication avec le moteur de code local."],
                currentIndex: 0,
                promptSource: text
            });
            saveConversations();
            renderCurrentChat();
        }
    });

    // Initialisation
    loadConversations();
});