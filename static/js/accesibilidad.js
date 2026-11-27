
/* ==================================================
   AUTOESCUELA SUROESTE
   MÓDULO DE ACCESIBILIDAD WEB
================================================== */

document.addEventListener("DOMContentLoaded", () => {

    const widget = document.getElementById("acc-widget");
    const toggle = document.getElementById("acc-toggle");
    const panel = document.getElementById("acc-panel");
    const close = document.getElementById("acc-close");
    const reset = document.getElementById("acc-reset");
    const status = document.getElementById("acc-status");

    if (!widget || !toggle || !panel || !close || !reset || !status) {
        return;
    }

    const buttons = widget.querySelectorAll("[data-action]");
    const colorToggle = document.getElementById("acc-color-toggle");
    const colorPanel = document.getElementById("acc-color-panel");
    const colorClose = document.getElementById("acc-color-close");
    const colorReset = document.getElementById("acc-color-reset");
    const colorInputs = widget.querySelectorAll('input[name="acc-color-mode"]');
    const colorModes = {
        normal: "Colores originales",
        protanopia: "Protanopia",
        deuteranopia: "Deuteranopia",
        tritanopia: "Tritanopia",
        grayscale: "Escala de grises"
    };
    const STORAGE_KEY = "suroeste_accesibilidad";

    /* ==================================================
       CONFIGURACIÓN INICIAL
    ================================================== */

    const defaultSettings = {
        fontSize: 100,
        contrast: false,
        reading: false,
        colorMode: "normal",
        links: false,
        cursor: false
    };

    let settings = { ...defaultSettings };
    let readingActive = false;
    let messageTimer;

    const originalFonts = new Map();

    /* ==================================================
       CARGAR PREFERENCIAS
    ================================================== */

    try {

        const saved = localStorage.getItem(STORAGE_KEY);

        if (saved) {

            const parsed = JSON.parse(saved);

            Object.keys(defaultSettings).forEach(key => {

                if (typeof parsed[key] === typeof defaultSettings[key]) {
                    settings[key] = parsed[key];
                }

            });

            // Migrar preferencias de la versión anterior.
            if (!Object.prototype.hasOwnProperty.call(parsed, "colorMode") && parsed.color === true) {
                settings.colorMode = "grayscale";
            }
            if (!Object.prototype.hasOwnProperty.call(colorModes, settings.colorMode)) {
                settings.colorMode = "normal";
            }

            settings.fontSize = Math.min(
                200,
                Math.max(80, settings.fontSize || 100)
            );

        }

    } catch (error) {

        console.warn("No se pudieron cargar las preferencias.");

    }

    /* ==================================================
       GUARDAR PREFERENCIAS
    ================================================== */

    function saveSettings() {

        try {

            localStorage.setItem(
                STORAGE_KEY,
                JSON.stringify(settings)
            );

        } catch (error) {

            console.warn("No se pudieron guardar las preferencias.");

        }

    }

    /* ==================================================
       MENSAJES DEL PANEL
    ================================================== */

    function showMessage(message) {

        clearTimeout(messageTimer);

        status.textContent = message;

        messageTimer = setTimeout(() => {

            status.textContent = "";

        }, 5000);

    }

    /* ==================================================
       ABRIR Y CERRAR MENÚ
    ================================================== */

    function openPanel() {

        panel.hidden = false;

        toggle.setAttribute("aria-expanded", "true");
        toggle.setAttribute("aria-label", "Cerrar menú de accesibilidad");

        close.focus();

    }

    function closeColorPanel(restoreFocus = true) {
        if (!colorPanel || !colorToggle) return;
        colorPanel.hidden = true;
        colorToggle.setAttribute("aria-expanded", "false");
        if (restoreFocus) colorToggle.focus();
    }

    function toggleColorPanel() {
        if (!colorPanel || !colorToggle) return;
        if (!colorPanel.hidden) {
            closeColorPanel();
            return;
        }
        colorPanel.hidden = false;
        colorToggle.setAttribute("aria-expanded", "true");
        const selected = [...colorInputs].find(input => input.checked);
        if (selected) selected.focus();
    }

    function setColorMode(mode) {
        if (!Object.prototype.hasOwnProperty.call(colorModes, mode)) return;
        settings.colorMode = mode;
        applySettings();
        saveSettings();
        showMessage(mode === "normal" ? "Colores originales restaurados." : "Modo de color: " + colorModes[mode]);
    }

    colorInputs.forEach(input => input.addEventListener("change", () => {
        if (input.checked) setColorMode(input.value);
    }));
    if (colorClose) colorClose.addEventListener("click", () => closeColorPanel());
    if (colorReset) colorReset.addEventListener("click", () => setColorMode("normal"));

    function closePanel(restoreFocus = true) {

        closeColorPanel(false);

        panel.hidden = true;

        toggle.setAttribute("aria-expanded", "false");
        toggle.setAttribute("aria-label", "Abrir menú de accesibilidad");

        if (restoreFocus) {
            toggle.focus();
        }

    }

    toggle.addEventListener("click", () => {

        if (panel.hidden) {
            openPanel();
        } else {
            closePanel();
        }

    });

    close.addEventListener("click", () => {
        closePanel();
    });

    /* Cerrar con tecla ESC */

    document.addEventListener("keydown", event => {

        if (event.key === "Escape" && !panel.hidden) {

            event.preventDefault();
            if (colorPanel && !colorPanel.hidden) {
                closeColorPanel();
            } else {
                closePanel();
            }

        }

    });

    /* Cerrar al pulsar fuera */

    document.addEventListener("click", event => {

        if (!panel.hidden && !widget.contains(event.target)) {

            closePanel(false);

        }

    });

    /* ==================================================
       AUMENTAR Y DISMINUIR LETRA
    ================================================== */

    function applyFontSize() {

        const elements = document.querySelectorAll(
            "h1, h2, h3, h4, h5, h6, p, a, span, small, " +
            "strong, label, li, button, input, select, " +
            "textarea, th, td, legend"
        );

        /* Restaurar tamaños originales antes de calcular */

        originalFonts.forEach((original, element) => {

            if (original.value) {

                element.style.setProperty(
                    "font-size",
                    original.value,
                    original.priority
                );

            } else {

                element.style.removeProperty("font-size");

            }

        });

        if (settings.fontSize === 100) {
            return;
        }

        const sizes = [];

        elements.forEach(element => {

            if (
                widget.contains(element) ||
                element.matches("i, [class*='fa-']")
            ) {
                return;
            }

            if (!originalFonts.has(element)) {

                originalFonts.set(element, {
                    value: element.style.getPropertyValue("font-size"),
                    priority: element.style.getPropertyPriority("font-size")
                });

            }

            const baseSize = parseFloat(
                window.getComputedStyle(element).fontSize
            );

            if (Number.isFinite(baseSize)) {

                sizes.push({
                    element,
                    size: baseSize * settings.fontSize / 100
                });

            }

        });

        sizes.forEach(item => {

            item.element.style.setProperty(
                "font-size",
                `${item.size}px`,
                "important"
            );

        });

    }

    /* ==================================================
       APLICAR PREFERENCIAS
    ================================================== */

    function applySettings() {

        document.body.classList.toggle(
            "acc-contrast",
            settings.contrast
        );

        document.body.classList.toggle(
            "acc-reading",
            settings.reading
        );

        document.body.classList.remove("acc-color");
        Object.keys(colorModes).filter(mode => mode !== "normal").forEach(mode => {
            document.body.classList.toggle("acc-" + mode, settings.colorMode === mode);
        });
        colorInputs.forEach(input => {
            input.checked = input.value === settings.colorMode;
        });

        document.body.classList.toggle(
            "acc-links",
            settings.links
        );

        document.body.classList.toggle(
            "acc-cursor",
            settings.cursor
        );

        applyFontSize();
        updateButtons();

    }

    /* ==================================================
       ACTUALIZAR ESTADO DE LOS BOTONES
    ================================================== */

    function updateButtons() {

        buttons.forEach(button => {

            const action = button.dataset.action;

            if (action === "increase") {

                button.disabled = settings.fontSize >= 200;
                return;

            }

            if (action === "decrease") {

                button.disabled = settings.fontSize <= 80;
                return;

            }

            let active = false;

            if (action === "reader") {

                active = readingActive;

            } else if (action === "color") {

                active = settings.colorMode !== "normal";

            } else {

                active = Boolean(settings[action]);

            }

            button.classList.toggle("active", active);

            button.setAttribute(
                "aria-pressed",
                String(active)
            );

        });

    }

    /* ==================================================
       LECTOR DE TEXTO POR VOZ
    ================================================== */

    function stopReading() {

        readingActive = false;

        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }

        updateButtons();

    }

    function startReading() {

        if (!("speechSynthesis" in window)) {

            showMessage(
                "Tu navegador no admite la lectura por voz."
            );

            return;

        }

        if (readingActive) {

            stopReading();
            showMessage("Lectura detenida.");

            return;

        }

        const selectedText = window.getSelection()
            .toString()
            .trim();

        const content = document.querySelector("main") ||
                        document.body;

        let text = selectedText;

        if (!text) {

            const copy = content.cloneNode(true);

            copy.querySelectorAll(
                "#acc-widget, script, style, [hidden], input, textarea"
            ).forEach(element => element.remove());

            text = copy.textContent.trim();

        }

        text = text.replace(/\s+/g, " ").trim();

        if (!text) {

            showMessage("No hay texto disponible para leer.");

            return;

        }

        window.speechSynthesis.cancel();

        const speech = new SpeechSynthesisUtterance(text);

        speech.lang = "es-CO";
        speech.rate = 0.9;
        speech.pitch = 1;
        speech.volume = 1;

        const voices = window.speechSynthesis.getVoices();

        const spanishVoice =
            voices.find(voice => voice.lang === "es-CO") ||
            voices.find(voice => voice.lang.startsWith("es"));

        if (spanishVoice) {

            speech.voice = spanishVoice;

        }

        speech.onend = () => {

            readingActive = false;
            updateButtons();

            showMessage("Lectura finalizada.");

        };

        speech.onerror = event => {

            readingActive = false;
            updateButtons();

            if (
                event.error !== "canceled" &&
                event.error !== "interrupted"
            ) {

                showMessage("No se pudo realizar la lectura.");

            }

        };

        readingActive = true;

        updateButtons();

        window.speechSynthesis.speak(speech);

        showMessage("Lectura por voz activada.");

    }

    /* ==================================================
       ACCIONES DEL MENÚ
    ================================================== */

    buttons.forEach(button => {

        button.addEventListener("click", () => {

            const action = button.dataset.action;

            switch (action) {

                case "increase":

                    settings.fontSize = Math.min(
                        200,
                        settings.fontSize + 10
                    );

                    showMessage(
                        `Tamaño de letra: ${settings.fontSize}%`
                    );

                    break;

                case "decrease":

                    settings.fontSize = Math.max(
                        80,
                        settings.fontSize - 10
                    );

                    showMessage(
                        `Tamaño de letra: ${settings.fontSize}%`
                    );

                    break;

                case "contrast":

                    settings.contrast = !settings.contrast;

                    showMessage(
                        settings.contrast
                            ? "Alto contraste activado."
                            : "Alto contraste desactivado."
                    );

                    break;

                case "reading":

                    settings.reading = !settings.reading;

                    showMessage(
                        settings.reading
                            ? "Lectura fácil activada."
                            : "Lectura fácil desactivada."
                    );

                    break;

                case "reader":

                    startReading();
                    return;

                case "color":

                    toggleColorPanel();
                    return;

                case "links":

                    settings.links = !settings.links;

                    showMessage(
                        settings.links
                            ? "Enlaces resaltados."
                            : "Resaltado desactivado."
                    );

                    break;

                case "cursor":

                    settings.cursor = !settings.cursor;

                    showMessage(
                        settings.cursor
                            ? "Cursor grande activado."
                            : "Cursor normal restaurado."
                    );

                    break;

                default:

                    return;

            }

            applySettings();
            saveSettings();

        });

    });

    /* ==================================================
       RESTABLECER CONFIGURACIÓN
    ================================================== */

    reset.addEventListener("click", () => {

        stopReading();

        settings = { ...defaultSettings };
        closeColorPanel(false);

        applySettings();

        try {

            localStorage.removeItem(STORAGE_KEY);

        } catch (error) {

            console.warn("No se pudieron eliminar las preferencias.");

        }

        showMessage("Configuración original restaurada.");

    });

    /* ==================================================
       ADAPTACIÓN AL CAMBIAR TAMAÑO DE PANTALLA
    ================================================== */

    let resizeTimer;

    window.addEventListener("resize", () => {

        clearTimeout(resizeTimer);

        resizeTimer = setTimeout(() => {

            applyFontSize();

        }, 150);

    });

    /* Detener lectura al salir de la página */

    window.addEventListener("pagehide", () => {

        stopReading();

    });

    /* ==================================================
       INICIAR MÓDULO
    ================================================== */

    applySettings();

});
