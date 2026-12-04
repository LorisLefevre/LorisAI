document.addEventListener('DOMContentLoaded', () => {
    const appLayout = document.getElementById('appLayout');
    const chatBox = document.getElementById('chatBox');
    const chatForm = document.getElementById('chatForm');
    const userInput = document.getElementById('userInput');
    const imageInput = document.getElementById('imageInput');
    const sendBtn = document.getElementById('sendBtn');
    const convoList = document.getElementById('convoList');
    const newChatBtn = document.getElementById('newChatBtn');
    const headerTitle = document.getElementById('currentConvoHeaderTitle');
    const modelSelector = document.getElementById('modelSelector');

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

    // Ferme tous les dropdowns au clic en dehors
    document.addEventListener("click", () => {
        if (profileDropdownContent) profileDropdownContent.style.display = "none";
        if (spacesDropdownContent) spacesDropdownContent.style.display = "none";
    });


    const themeToggleBtn = document.getElementById('themeToggleBtn');

    // Éléments du sélecteur d'image et de prévisualisation
    const photoMenuTrigger = document.getElementById('photoMenuTrigger');
    const photoDropdown = document.getElementById('photoDropdown');
    const btnPickLocal = document.getElementById('btnPickLocal');
    const btnPickGallery = document.getElementById('btnPickGallery');
    const galleryModal = document.getElementById('galleryPickerModal');
    const closeGalleryBtn = document.getElementById('closeGalleryModalBtn');
    const galleryGrid = document.getElementById('galleryGrid');

    const previewContainer = document.getElementById('promptPreviewContainer');
    const previewImg = document.getElementById('promptPreviewImg');
    const previewName = document.getElementById('promptPreviewName');
    const removePreviewBtn = document.getElementById('removePreviewBtn');

    // Modale d'agrandissement d'image (Lightbox)
    const imageModal = document.getElementById('imageModal');
    const modalImg = document.getElementById('modalImg');
    const closeModalBtn = document.getElementById('closeModalBtn');

    const USER_PRENOM = appLayout ? (appLayout.getAttribute('data-user') || 'Utilisateur') : 'Utilisateur';

    // Éléments Sidebar
    const toggleSidebarBtn = document.getElementById("toggleSidebarBtn");
    const closeSidebarBtn = document.getElementById("closeSidebarBtn");
    const sidebar = document.getElementById("sidebar");
    const sidebarOverlay = document.getElementById("sidebarOverlay");

    const MAX_VERSIONS = 100;

    let conversations = [];
    let currentConvoId = null;

    let stagedFile = null;
    let stagedServerName = null;
    let stagedDataUrl = null;

    // --- GESTION DU THÈME PERSISTANT ---
    // --- GESTION DU THÈME PERSISTANT ---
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

    // --- GESTION DU CHAMP TEXTE AUTO-EXTENSIBLE ---
    function resizeInput() {
        userInput.style.height = 'auto';
        const newHeight = userInput.scrollHeight;
        if (newHeight > 200) {
            userInput.style.height = '200px';
            userInput.style.overflowY = 'auto';
        } else {
            userInput.style.height = newHeight + 'px';
            userInput.style.overflowY = 'hidden';
        }
    }

    userInput.addEventListener('input', resizeInput);

    userInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            chatForm.requestSubmit();
        }
    });


    function resetInputHeight() {
        userInput.style.height = 'auto';
        userInput.style.overflowY = 'hidden';
    }

    // --- GESTION DU VOLET LATÉRAL ---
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

    // --- SESSIONS VIA API MYSQL ---
    async function loadConversations() {
        try {
            const res = await fetch("/api/conversations?type=chat");
            if (res.ok) {
                conversations = await res.json();
            } else {
                conversations = [];
            }
        } catch (err) {
            console.error("Erreur de récupération MySQL :", err);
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
        fetch("/api/conversations?type=chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(conversations)
        }).catch(err => console.error("Erreur d'enregistrement MySQL :", err));
    }

    function getCurrentConvo() {
        return conversations.find(c => c.id === currentConvoId);
    }

    function createNewConversation() {
        const newId = 'convo_' + Date.now();
        const welcomeText = `Bonjour ${USER_PRENOM} ! Je suis LorisAI. Pose-moi une question ou envoie-moi une photo à analyser !`;

        const newConvo = {
            id: newId,
            title: "Nouvelle discussion",
            messages: [
                {
                    sender: 'ai',
                    versions: [welcomeText],
                    currentIndex: 0,
                    requestPayload: null
                }
            ]
        };

        conversations.unshift(newConvo);
        currentConvoId = newId;
        saveConversations();
        renderSidebar();
        renderCurrentChat();
    }

    function selectConversation(id) {
        currentConvoId = id;
        renderSidebar();
        renderCurrentChat();
    }

    function renameConversation(id, e) {
        e.stopPropagation();
        const convo = conversations.find(c => c.id === id);
        if (!convo) return;
        const newTitle = prompt("Renommer la discussion :", convo.title);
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
            alert("Vous devez conserver au moins une discussion.");
            return;
        }
        if (!confirm("Voulez-vous vraiment supprimer cette discussion ?")) return;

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
                <span class="convo-title" title="${convo.title}">💬 ${convo.title}</span>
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

    function renderCurrentChat() {
        chatBox.innerHTML = '';
        const convo = getCurrentConvo();
        if (!convo) return;

        headerTitle.textContent = convo.title;

        convo.messages.forEach(msg => {
            if (msg.sender === 'user') {
                appendUserMessageDOM(msg.text, msg.imageUrl);
            } else if (msg.sender === 'ai') {
                createAiMessageDOM(msg);
            }
        });
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    function appendUserMessageDOM(text, imageUrl = null) {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message user';
        let content = `<strong>Toi :</strong> `;
        if (imageUrl) {
            content += `<br><img src="${imageUrl}" style="max-width: 350px; max-height: 280px; border-radius: 8px; margin: 10px 0; display: block; object-fit: cover;">`;
        }
        if (text) {
            content += text.replace(/\n/g, '<br>');
        }
        msgDiv.innerHTML = content;
        chatBox.appendChild(msgDiv);
    }

    function createAiMessageDOM(msgObj) {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message ai';

        msgDiv.innerHTML = `
            <div class="ai-header"><strong>AI :</strong></div>
            <div class="ai-content-text"></div>
            <div class="ai-actions-toolbar">
                <button type="button" class="version-nav-btn prev-btn" title="Version précédente">◀</button>
                <span class="version-counter">1/1</span>
                <button type="button" class="version-nav-btn next-btn" title="Version suivante">▶</button>
                <button type="button" class="reload-btn" title="Régénérer">🔄</button>
            </div>
        `;

        chatBox.appendChild(msgDiv);
        updateAiMessageView(msgDiv, msgObj);
    }

    function updateAiMessageView(msgDiv, msgObj) {
        const contentDiv = msgDiv.querySelector('.ai-content-text');
        const counterSpan = msgDiv.querySelector('.version-counter');
        const prevBtn = msgDiv.querySelector('.prev-btn');
        const nextBtn = msgDiv.querySelector('.next-btn');
        const reloadBtn = msgDiv.querySelector('.reload-btn');

        const currentText = msgObj.versions[msgObj.currentIndex] || "";
        const currentMediaUrl = (msgObj.mediaUrls && msgObj.mediaUrls[msgObj.currentIndex]) || null;
        const currentMediaType = (msgObj.mediaTypes && msgObj.mediaTypes[msgObj.currentIndex]) || null;

        let mediaHtml = '';
        if (currentMediaUrl) {
            if (currentMediaType === 'video') {
                mediaHtml = `
                    <div style="margin: 10px 0;">
                        <video controls autoplay loop playsinline style="max-width: 380px; max-height: 380px; border-radius: 8px; display: block; box-shadow: 0 4px 12px rgba(0,0,0,0.3);">
                            <source src="${currentMediaUrl}" type="video/mp4">
                            Votre navigateur ne supporte pas la lecture vidéo.
                        </video>
                    </div>`;
            } else if (currentMediaType === 'image') {
                mediaHtml = `
                    <div style="margin: 10px 0;">
                        <img src="${currentMediaUrl}" style="max-width: 350px; max-height: 280px; border-radius: 8px; display: block; object-fit: cover; box-shadow: 0 4px 12px rgba(0,0,0,0.3);">
                    </div>`;
            }
        }

        contentDiv.innerHTML = `${mediaHtml}<div>${currentText.replace(/\n/g, '<br>')}</div>`;

        const total = msgObj.versions.length;
        const currentNum = msgObj.currentIndex + 1;
        counterSpan.textContent = `${currentNum}/${total}`;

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
    }

    // --- RÉGÉNÉRATION ---
    async function handleRegenerate(msgDiv, msgObj) {
        if (msgObj.versions.length >= MAX_VERSIONS || !msgObj.requestPayload) return;

        const reloadBtn = msgDiv.querySelector('.reload-btn');
        const contentDiv = msgDiv.querySelector('.ai-content-text');
        reloadBtn.disabled = true;

        const oldText = contentDiv.innerHTML;
        contentDiv.innerHTML = "<em>Régénération en cours...</em>";

        try {
            const formData = new FormData();
            if (msgObj.requestPayload.prompt) {
                formData.append('prompt', msgObj.requestPayload.prompt);
            }

            const currentTier = modelSelector ? modelSelector.value : 'medium';
            formData.append('model_tier', currentTier);

            if (msgObj.requestPayload.savedFilename) {
                formData.append('existing_image_name', msgObj.requestPayload.savedFilename);
            } else if (msgObj.requestPayload.imageBase64) {
                const res = await fetch(msgObj.requestPayload.imageBase64);
                const blob = await res.blob();
                formData.append('image', blob, "image.jpg");
            }

            const response = await fetch('/api/chat', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            const newResponse = data.response || "Aucune réponse reçue.";

            if (data.saved_filename) {
                msgObj.requestPayload.savedFilename = data.saved_filename;
            }

            if (!msgObj.mediaUrls) msgObj.mediaUrls = [];
            if (!msgObj.mediaTypes) msgObj.mediaTypes = [];

            msgObj.versions.push(newResponse);
            msgObj.mediaUrls.push(data.media_url || null);
            msgObj.mediaTypes.push(data.media_type || null);

            msgObj.currentIndex = msgObj.versions.length - 1;
            saveConversations();
            updateAiMessageView(msgDiv, msgObj);
        } catch (err) {
            contentDiv.innerHTML = oldText;
            alert("Erreur lors de la régénération.");
            updateAiMessageView(msgDiv, msgObj);
        }
    }

    // --- GESTION PHOTO ---
    if (photoMenuTrigger && photoDropdown) {
        photoMenuTrigger.onclick = (e) => {
            e.stopPropagation();
            photoDropdown.style.display = photoDropdown.style.display === 'none' ? 'flex' : 'none';
        };

        document.addEventListener('click', () => {
            photoDropdown.style.display = 'none';
        });
    }

    if (btnPickLocal) {
        btnPickLocal.onclick = () => {
            if (photoDropdown) photoDropdown.style.display = 'none';
            imageInput.click();
        };
    }

    imageInput.addEventListener('change', () => {
        if (imageInput.files && imageInput.files[0]) {
            const file = imageInput.files[0];
            stagedFile = file;
            stagedServerName = null;

            const reader = new FileReader();
            reader.onload = (e) => {
                stagedDataUrl = e.target.result;
                showPreview(stagedDataUrl, file.name);
            };
            reader.readAsDataURL(file);
        }
    });

    if (btnPickGallery) {
        btnPickGallery.onclick = async () => {
            if (photoDropdown) photoDropdown.style.display = 'none';
            galleryGrid.innerHTML = '<div style="color: #94a3b8; grid-column: 1/-1;">Chargement des fichiers...</div>';
            galleryModal.style.display = 'flex';

            try {
                const res = await fetch('/api/uploads/list');
                const data = await res.json();
                galleryGrid.innerHTML = '';

                if (data.images && data.images.length > 0) {
                    data.images.forEach(img => {
                        const item = document.createElement('div');
                        item.className = 'gallery-picker-item';
                        item.title = img.filename;
                        item.innerHTML = `<img src="${img.url}" loading="lazy">`;
                        item.onclick = () => {
                            stagedFile = null;
                            stagedServerName = img.filename;
                            stagedDataUrl = img.url;
                            showPreview(img.url, img.filename);
                            galleryModal.style.display = 'none';
                        };
                        galleryGrid.appendChild(item);
                    });
                } else {
                    galleryGrid.innerHTML = '<div style="color: #94a3b8; grid-column: 1/-1;">Aucune image trouvée dans /uploads.</div>';
                }
            } catch (e) {
                galleryGrid.innerHTML = '<div style="color: #ef4444; grid-column: 1/-1;">Erreur lors du chargement.</div>';
            }
        };
    }

    if (closeGalleryBtn) {
        closeGalleryBtn.onclick = () => {
            galleryModal.style.display = 'none';
        };
    }

    function showPreview(url, name) {
        if (previewImg && previewName && previewContainer) {
            previewImg.src = url;
            previewName.textContent = name;
            previewContainer.style.display = 'flex';
        }
    }

    function clearPreview() {
        stagedFile = null;
        stagedServerName = null;
        stagedDataUrl = null;
        imageInput.value = '';
        if (previewImg) previewImg.src = '';
        if (previewName) previewName.textContent = '';
        if (previewContainer) previewContainer.style.display = 'none';
    }

    if (removePreviewBtn) removePreviewBtn.onclick = clearPreview;
    newChatBtn.onclick = () => createNewConversation();

    // --- SOUMISSION DU FORMULAIRE ET CHRONOMÈTRE DIRECT ---
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const prompt = userInput.value.trim();

        if (!prompt && !stagedFile && !stagedServerName) return;

        const convo = getCurrentConvo();
        if (!convo) return;

        const currentImageDisplay = stagedDataUrl;
        const sendStagedFile = stagedFile;
        const sendStagedServerName = stagedServerName;

        const userMsg = {
            sender: 'user',
            text: prompt,
            imageUrl: currentImageDisplay
        };
        convo.messages.push(userMsg);

        if (convo.title === "Nouvelle discussion") {
            convo.title = prompt ? (prompt.length > 50 ? prompt.substring(0, 50) + '...' : prompt) : "Analyse d'image";
            headerTitle.textContent = convo.title;
            renderSidebar();
        }

        appendUserMessageDOM(prompt, currentImageDisplay);
        chatBox.scrollTop = chatBox.scrollHeight;

        const formData = new FormData();
        if (prompt) formData.append('prompt', prompt);

        const selectedTier = modelSelector ? modelSelector.value : 'medium';
        formData.append('model_tier', selectedTier);

        if (sendStagedFile) {
            formData.append('image', sendStagedFile);
        } else if (sendStagedServerName) {
            formData.append('existing_image_name', sendStagedServerName);
        }

        userInput.value = '';
        resetInputHeight();
        clearPreview();
        userInput.disabled = true;
        sendBtn.disabled = true;

        const tierLabels = { small: "1.5B", medium: "3B", big: "7B", cloud: "Cloud" };

        // Bulle d'attente avec chronomètre précis
        const loadingBubble = document.createElement("div");
        loadingBubble.className = "message ai loading-bubble";
        loadingBubble.innerHTML = `
            <div style="display: flex; align-items: center; gap: 10px;">
                <span class="spinner" style="display:inline-block; width:14px; height:14px; border:2px solid #ccc; border-top-color:#0284c7; border-radius:50%; animation: spin 0.8s linear infinite;"></span>
                <span><strong>LorisAI [${tierLabels[selectedTier] || "3B"}]</strong> réfléchit...</span>
            </div>
            <div style="margin-top: 6px; font-size: 0.85em; color: var(--text-muted, #94a3b8);">
                Temps d'exécution : <strong id="chatTimerElapsed" style="color: #38bdf8;">0</strong>s
            </div>
        `;
        chatBox.appendChild(loadingBubble);
        chatBox.scrollTop = chatBox.scrollHeight;

        let elapsed = 0;
        const timerInterval = setInterval(() => {
            elapsed++;
            const timerEl = loadingBubble.querySelector("#chatTimerElapsed");
            if (timerEl) timerEl.textContent = elapsed;
        }, 1000);

        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                body: formData
            });

            clearInterval(timerInterval);
            if (chatBox.contains(loadingBubble)) {
                chatBox.removeChild(loadingBubble);
            }

            const data = await response.json();
            const aiResponseText = data.response || "Aucune réponse reçue.";

            const payloadMemory = {
                prompt: prompt,
                imageBase64: currentImageDisplay,
                savedFilename: data.saved_filename || sendStagedServerName || null
            };

            const aiMsg = {
                sender: 'ai',
                versions: [aiResponseText],
                mediaUrls: [data.media_url || null],
                mediaTypes: [data.media_type || null],
                currentIndex: 0,
                requestPayload: payloadMemory,
                generationTime: elapsed
            };

            convo.messages.push(aiMsg);
            saveConversations();
            createAiMessageDOM(aiMsg);

        } catch (err) {
            clearInterval(timerInterval);
            if (chatBox.contains(loadingBubble)) {
                chatBox.removeChild(loadingBubble);
            }

            const errorMsg = {
                sender: 'ai',
                versions: ["Erreur de communication avec le serveur."],
                mediaUrls: [null],
                mediaTypes: [null],
                currentIndex: 0,
                requestPayload: { prompt: prompt, imageBase64: currentImageDisplay, savedFilename: sendStagedServerName }
            };
            convo.messages.push(errorMsg);
            saveConversations();
            createAiMessageDOM(errorMsg);
        } finally {
            chatBox.scrollTop = chatBox.scrollHeight;
            userInput.disabled = false;
            sendBtn.disabled = false;
            userInput.focus();
        }
    });

    // --- VISIONNEUSE LIGHTBOX ---
    if (imageModal && modalImg) {
        chatBox.addEventListener('click', (e) => {
            if (e.target.tagName === 'IMG') {
                modalImg.src = e.target.src;
                imageModal.classList.add('open');
            }
        });

        function closeChatModal() {
            imageModal.classList.remove('open');
            modalImg.src = '';
        }

        if (closeModalBtn) closeModalBtn.addEventListener('click', closeChatModal);
        imageModal.addEventListener('click', (e) => {
            if (e.target !== modalImg) closeChatModal();
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && imageModal.classList.contains('open')) {
                closeChatModal();
            }
        });
    }

    loadConversations();
});