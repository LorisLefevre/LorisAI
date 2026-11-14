document.addEventListener("DOMContentLoaded", () => {
    // Applique le thème si présent dans localStorage
    const savedTheme = localStorage.getItem("lorisai_theme");
    if (savedTheme === "light") {
        document.body.classList.add("light-theme");
    }
});