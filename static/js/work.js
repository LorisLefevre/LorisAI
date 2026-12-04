document.addEventListener("DOMContentLoaded", () => {
    const appLayout = document.getElementById("appLayout");
    const chatBox = document.getElementById("workChatBox");
    const workForm = document.getElementById("workForm");
    const workInput = document.getElementById("workInput");
    const workSendBtn = document.getElementById("workSendBtn");
    const headerTitle = document.getElementById("currentConvoHeaderTitle");
    const workModelSelector = document.getElementById("workModelSelector");
    const themeToggleBtn = document.getElementById("themeToggleBtn");

    // Menus déroulants (Espaces & Mon Compte)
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

    // Gestion du thème
    function initTheme() {
        const savedTheme = localStorage.getItem("lorisai_theme");
        if (savedTheme === "light") {
            document.body.classList.add("light-theme");
        } else {
            document.body.classList.remove("light-theme");
        }
    }

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener("click", () => {
            const isLight = document.body.classList.toggle("light-theme");
            localStorage.setItem("lorisai_theme", isLight ? "light" : "dark");
        });
    }
    initTheme();

    // Éléments Sidebar
    const sidebar = document.getElementById("sidebar");
    const toggleSidebarBtn = document.getElementById("toggleSidebarBtn");
    const closeSidebarBtn = document.getElementById("closeSidebarBtn");
    const sidebarOverlay = document.getElementById("sidebarOverlay");
    const convoList = document.getElementById("convoList");
    const newChatBtn = document.getElementById("newChatBtn");

    // Éléments pièce jointe document
    const attachDocBtn = document.getElementById("attachDocBtn");
    const docInput = document.getElementById("docInput");
    const docPreviewContainer = document.getElementById("docPreviewContainer");
    const docPreviewName = document.getElementById("docPreviewName");
    const docPreviewSize = document.getElementById("docPreviewSize");
    const removeDocBtn = document.getElementById("removeDocBtn");

    const USER_PRENOM = appLayout ? (appLayout.dataset.user || "Utilisateur") : "Utilisateur";
    const MAX_VERSIONS = 50;

    let conversations = [];
    let currentConvoId = null;
    let stagedDocFile = null;

    // --- AUTO-REDIMENSIONNEMENT DU TEXTAREA ---
    function resizeInput() {
        workInput.style.height = "auto";
        const newHeight = workInput.scrollHeight;
        if (newHeight > 200) {
            workInput.style.height = "200px";
            workInput.style.overflowY = "auto";
        } else {
            workInput.style.height = newHeight + "px";
            workInput.style.overflowY = "hidden";
        }
    }

    workInput.addEventListener("input", resizeInput);
    workInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            workForm.requestSubmit();
        }
    });

    function resetInputHeight() {
        workInput.style.height = "auto";
        workInput.style.overflowY = "hidden";
    }

    // --- GESTION SIDEBAR ---
    function toggleSidebar() {
        if (window.innerWidth <= 768) {
            const isOpen = sidebar.classList.contains("open");
            sidebar.classList.toggle("open", !isOpen);
            if (sidebarOverlay) sidebarOverlay.classList.toggle("active", !isOpen);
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

    // --- GESTION DU FICHIER JOINT ---
    function formatBytes(bytes) {
        if (!bytes) return "";
        if (bytes < 1024) return bytes + " o";
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " Ko";
        return (bytes / (1024 * 1024)).toFixed(1) + " Mo";
    }

    function clearDocPreview() {
        stagedDocFile = null;
        if (docInput) docInput.value = "";
        if (docPreviewName) docPreviewName.textContent = "";
        if (docPreviewSize) docPreviewSize.textContent = "";
        if (docPreviewContainer) docPreviewContainer.style.display = "none";
    }

    if (attachDocBtn && docInput) {
        attachDocBtn.addEventListener("click", () => docInput.click());

        docInput.addEventListener("change", () => {
            if (docInput.files && docInput.files[0]) {
                stagedDocFile = docInput.files[0];
                docPreviewName.textContent = stagedDocFile.name;
                docPreviewSize.textContent = `(${formatBytes(stagedDocFile.size)})`;
                docPreviewContainer.style.display = "flex";
                workInput.focus();
            }
        });
    }

    if (removeDocBtn) {
        removeDocBtn.addEventListener("click", clearDocPreview);
    }

    // --- SESSIONS VIA MYSQL (type=work) ---
    async function loadConversations() {
        try {
            const res = await fetch("/api/conversations?type=work");
            if (res.ok) {
                conversations = await res.json();
            } else {
                conversations = [];
            }
        } catch (err) {
            console.error("Erreur de récupération MySQL (work) :", err);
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
        fetch("/api/conversations?type=work", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(conversations)
        }).catch(err => console.error("Erreur d'enregistrement MySQL (work) :", err));
    }

    function getCurrentConvo() {
        return conversations.find(c => c.id === currentConvoId);
    }

    function createNewConversation() {
        const newId = "work_convo_" + Date.now();
        const welcomeText = `Bonjour ${USER_PRENOM} ! Bienvenue dans l'espace Working. Joins un document (.txt, .pdf, .docx, .odt, .md) pour que je l'analyse, ou colle un texte (email, scénario, rapport) à corriger ou améliorer.`;

        const newConvo = {
            id: newId,
            title: "Nouveau document",
            messages: [
                {
                    sender: "ai",
                    versions: [welcomeText],
                    currentIndex: 0,
                    requestPayload: null
                }
            ]
        };

        conversations.unshift(newConvo);
        currentConvoId = newId;
        clearDocPreview();
        saveConversations();
        renderSidebar();
        renderCurrentChat();
    }

    function selectConversation(id) {
        currentConvoId = id;
        clearDocPreview();
        renderSidebar();
        renderCurrentChat();
    }

    function renameConversation(id, e) {
        e.stopPropagation();
        const convo = conversations.find(c => c.id === id);
        if (!convo) return;
        const newTitle = prompt("Renommer le document :", convo.title);
        if (newTitle && newTitle.trim()) {
            convo.title = newTitle.trim();
            saveConversations();
            renderSidebar();
            if (currentConvoId === id) {
                headerTitle.textContent = convo.title;
            }
        }
    }

    async function deleteConversation(id, e) {
        e.stopPropagation();
        if (conversations.length <= 1) {
            alert("Vous devez conserver au moins un espace de travail.");
            return;
        }
        if (!confirm("Voulez-vous vraiment supprimer cet espace de travail ?")) return;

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
        convoList.innerHTML = "";
        conversations.forEach(convo => {
            const item = document.createElement("div");
            item.className = "convo-item" + (convo.id === currentConvoId ? " active" : "");
            item.onclick = () => selectConversation(convo.id);

            item.innerHTML = `
                <span class="convo-title" title="${convo.title}">💼 ${convo.title}</span>
                <div class="convo-actions">
                    <button type="button" class="btn-convo-action edit-btn" title="Renommer">✏️</button>
                    <button type="button" class="btn-convo-action del-btn" title="Supprimer">🗑️</button>
                </div>
            `;

            item.querySelector(".edit-btn").onclick = (e) => renameConversation(convo.id, e);
            item.querySelector(".del-btn").onclick = (e) => deleteConversation(convo.id, e);

            convoList.appendChild(item);
        });
    }

    function escapeHtml(text) {
        return (text || "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
    }

    function renderCurrentChat() {
        chatBox.innerHTML = "";
        const convo = getCurrentConvo();
        if (!convo) return;

        headerTitle.textContent = convo.title;

        convo.messages.forEach(msg => {
            if (msg.sender === "user") {
                appendUserMessageDOM(msg.text, msg.docName);
            } else if (msg.sender === "ai") {
                createAiMessageDOM(msg);
            }
        });
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    function appendUserMessageDOM(text, docName = null) {
        const msgDiv = document.createElement("div");
        msgDiv.className = "message user";
        let content = `<strong>Toi :</strong>`;
        if (docName) {
            content += `<br><div class="user-doc-badge">📄 ${escapeHtml(docName)}</div>`;
        }
        if (text) {
            content += `<div style="margin-top: 4px;">${escapeHtml(text).replace(/\n/g, "<br>")}</div>`;
        }
        msgDiv.innerHTML = content;
        chatBox.appendChild(msgDiv);
    }

    function createAiMessageDOM(msgObj) {
        const msgDiv = document.createElement("div");
        msgDiv.className = "message ai";

        msgDiv.innerHTML = `
            <div class="ai-header"><strong>LorisAI [Working] :</strong></div>
            <div class="ai-content-text"></div>
            <div class="ai-actions-toolbar">
                <button type="button" class="version-nav-btn prev-btn" title="Version précédente">◀</button>
                <span class="version-counter">1/1</span>
                <button type="button" class="version-nav-btn next-btn" title="Version suivante">▶</button>
                <button type="button" class="reload-btn" title="Régénérer">🔄</button>
                <button type="button" class="copy-work-btn" title="Copier le texte">📋 Copier</button>
            </div>
        `;

        chatBox.appendChild(msgDiv);
        updateAiMessageView(msgDiv, msgObj);
    }

    function updateAiMessageView(msgDiv, msgObj) {
        const contentDiv = msgDiv.querySelector(".ai-content-text");
        const counterSpan = msgDiv.querySelector(".version-counter");
        const prevBtn = msgDiv.querySelector(".prev-btn");
        const nextBtn = msgDiv.querySelector(".next-btn");
        const reloadBtn = msgDiv.querySelector(".reload-btn");
        const copyBtn = msgDiv.querySelector(".copy-work-btn");

        const currentText = msgObj.versions[msgObj.currentIndex] || "";
        contentDiv.innerHTML = `<div>${escapeHtml(currentText).replace(/\n/g, "<br>")}</div>`;

        const total = msgObj.versions.length;
        counterSpan.textContent = `${msgObj.currentIndex + 1}/${total}`;

        prevBtn.disabled = msgObj.currentIndex === 0;
        nextBtn.disabled = msgObj.currentIndex === total - 1;
        reloadBtn.disabled = total >= MAX_VERSIONS || !msgObj.requestPayload;

        prevBtn.onclick = () => {
            if (msgObj.currentIndex > 0) {
                msgObj.currentIndex--;
                saveConversations();
                updateAiMessageView(msgDiv, msgObj);
            }
        };

        nextBtn.onclick = () => {
            if (msgObj.currentIndex < msgObj.versions.length - 1) {
                msgObj.currentIndex++;
                saveConversations();
                updateAiMessageView(msgDiv, msgObj);
            }
        };

        reloadBtn.onclick = () => handleRegenerate(msgDiv, msgObj);

        copyBtn.onclick = async () => {
            try {
                await navigator.clipboard.writeText(currentText);
                const oldLabel = copyBtn.textContent;
                copyBtn.textContent = "✅ Copié !";
                setTimeout(() => { copyBtn.textContent = oldLabel; }, 1800);
            } catch (e) {
                alert("Impossible de copier automatiquement le texte.");
            }
        };
    }

    // --- RÉGÉNÉRATION ---
    async function handleRegenerate(msgDiv, msgObj) {
        if (msgObj.versions.length >= MAX_VERSIONS || !msgObj.requestPayload) return;

        const reloadBtn = msgDiv.querySelector(".reload-btn");
        const contentDiv = msgDiv.querySelector(".ai-content-text");
        reloadBtn.disabled = true;

        const oldHtml = contentDiv.innerHTML;
        contentDiv.innerHTML = "<em>Nouvelle rédaction en cours...</em>";

        try {
            const formData = new FormData();
            formData.append("convo_id", currentConvoId);
            if (msgObj.requestPayload.prompt) {
                formData.append("prompt", msgObj.requestPayload.prompt);
            }
            if (msgObj.requestPayload.savedDocName) {
                formData.append("existing_doc_name", msgObj.requestPayload.savedDocName);
            }
            const currentTier = workModelSelector ? workModelSelector.value : "cloud";
            formData.append("model_tier", currentTier);

            const response = await fetch("/api/work", {
                method: "POST",
                body: formData
            });
            const data = await response.json();
            const newResponse = data.response || "Aucune réponse reçue.";

            msgObj.versions.push(newResponse);
            msgObj.currentIndex = msgObj.versions.length - 1;
            saveConversations();
            updateAiMessageView(msgDiv, msgObj);
        } catch (err) {
            contentDiv.innerHTML = oldHtml;
            alert("Erreur lors de la régénération.");
            updateAiMessageView(msgDiv, msgObj);
        }
    }

    // --- ENVOI DU FORMULAIRE ---
    workForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const prompt = workInput.value.trim();
        if (!prompt && !stagedDocFile) return;

        const convo = getCurrentConvo();
        if (!convo) return;

        const fileToSend = stagedDocFile;
        const docDisplayName = fileToSend ? fileToSend.name : null;

        convo.messages.push({
            sender: "user",
            text: prompt,
            docName: docDisplayName
        });

        if (convo.title === "Nouveau document") {
            if (docDisplayName) {
                convo.title = docDisplayName.length > 35 ? docDisplayName.substring(0, 32) + "..." : docDisplayName;
            } else {
                convo.title = prompt.length > 40 ? prompt.substring(0, 37) + "..." : prompt;
            }
            headerTitle.textContent = convo.title;
            renderSidebar();
        }

        appendUserMessageDOM(prompt, docDisplayName);
        chatBox.scrollTop = chatBox.scrollHeight;

        const formData = new FormData();
        formData.append("convo_id", currentConvoId);
        if (prompt) formData.append("prompt", prompt);

        const selectedTier = workModelSelector ? workModelSelector.value : "cloud";
        formData.append("model_tier", selectedTier);

        if (fileToSend) {
            formData.append("document", fileToSend);
        } else if (convo.activeDocServerName) {
            // Permet de continuer à modifier le document déjà chargé dans cette session
            formData.append("existing_doc_name", convo.activeDocServerName);
        }

        workInput.value = "";
        resetInputHeight();
        clearDocPreview();
        workInput.disabled = true;
        workSendBtn.disabled = true;

        const tierLabels = { cloud: "Cloud", small: "1.5B", medium: "3B" };

        const loadingBubble = document.createElement("div");
        loadingBubble.className = "message ai loading-bubble";
        loadingBubble.innerHTML = `
            <div style="display: flex; align-items: center; gap: 10px;">
                <span class="spinner" style="display:inline-block; width:14px; height:14px; border:2px solid #ccc; border-top-color:#0d9488; border-radius:50%; animation: spin 0.8s linear infinite;"></span>
                <span><strong>LorisAI [Working - ${tierLabels[selectedTier] || "Cloud"}]</strong> analyse et rédige...</span>
            </div>
            <div style="margin-top: 6px; font-size: 0.85em; color: var(--text-muted, #94a3b8);">
                Temps d'exécution : <strong id="workTimerElapsed" style="color: #2dd4bf;">0</strong>s
            </div>
        `;
        chatBox.appendChild(loadingBubble);
        chatBox.scrollTop = chatBox.scrollHeight;

        let elapsed = 0;
        const timerInterval = setInterval(() => {
            elapsed++;
            const timerEl = loadingBubble.querySelector("#workTimerElapsed");
            if (timerEl) timerEl.textContent = elapsed;
        }, 1000);

        try {
            const response = await fetch("/api/work", {
                method: "POST",
                body: formData
            });

            clearInterval(timerInterval);
            if (chatBox.contains(loadingBubble)) chatBox.removeChild(loadingBubble);

            const data = await response.json();
            const aiResponseText = data.response || "Aucune réponse reçue.";

            if (data.saved_doc_name) {
                convo.activeDocServerName = data.saved_doc_name;
            }

            const aiMsg = {
                sender: "ai",
                versions: [aiResponseText],
                currentIndex: 0,
                requestPayload: {
                    prompt: prompt,
                    savedDocName: convo.activeDocServerName || null
                },
                generationTime: elapsed
            };

            convo.messages.push(aiMsg);
            saveConversations();
            createAiMessageDOM(aiMsg);
        } catch (err) {
            clearInterval(timerInterval);
            if (chatBox.contains(loadingBubble)) chatBox.removeChild(loadingBubble);

            const errorMsg = {
                sender: "ai",
                versions: ["Erreur de communication avec le serveur Working."],
                currentIndex: 0,
                requestPayload: { prompt: prompt }
            };
            convo.messages.push(errorMsg);
            saveConversations();
            createAiMessageDOM(errorMsg);
        } finally {
            chatBox.scrollTop = chatBox.scrollHeight;
            workInput.disabled = false;
            workSendBtn.disabled = false;
            workInput.focus();
        }
    });

    loadConversations();
});