document.addEventListener("DOMContentLoaded", () => {
    const savedTheme = localStorage.getItem("lorisai_theme");
    if (savedTheme === "light") {
        document.body.classList.add("light-theme");
    }
});

function switchCategory(catKey) {
    // 1. Désactive tous les boutons d'onglets
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    // 2. Masque tous les panneaux
    document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));

    // 3. Active l'onglet et le panneau ciblé
    event.currentTarget.classList.add('active');
    const targetTab = document.getElementById(`tab-${catKey}`);
    if (targetTab) {
        targetTab.classList.add('active');
    }

    // Pré-sélectionne la même catégorie dans le menu d'ajout au-dessus
    const catSelect = document.getElementById('categorySelect');
    if (catSelect) {
        catSelect.value = catKey;
    }
}

function enableEdit(id) {
    const viewDiv = document.getElementById(`view-${id}`);
    const editForm = document.getElementById(`edit-${id}`);
    if (viewDiv && editForm) {
        viewDiv.style.display = "none";
        editForm.style.display = "block";
    }
}

function disableEdit(id) {
    const viewDiv = document.getElementById(`view-${id}`);
    const editForm = document.getElementById(`edit-${id}`);
    if (viewDiv && editForm) {
        editForm.style.display = "none";
        viewDiv.style.display = "flex";
    }
}