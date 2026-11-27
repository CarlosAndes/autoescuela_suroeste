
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
    const keyboardPanel = document.getElementById("acc-keyboard-panel");
    const keyboardToggle = document.getElementById("acc-keyboard-toggle");
    const keyboardClose = document.getElementById("acc-keyboard-close");
    const helpVoice = document.getElementById("acc-help-voice");
    const helpRepeat = document.getElementById("acc-help-repeat");
    let speechKind = null;
    let speechVersion = 0;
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

    function closeKeyboardPanel(restoreFocus = true) {
        if (!keyboardPanel || !keyboardToggle) return;
        keyboardPanel.hidden = true;
        keyboardToggle.setAttribute("aria-expanded", "false");
        if (restoreFocus) keyboardToggle.focus();
    }

    function toggleKeyboardPanel() {
        if (!keyboardPanel || !keyboardToggle) return;
        if (!keyboardPanel.hidden) { closeKeyboardPanel(); return; }
        closeColorPanel(false);
        keyboardPanel.hidden = false;
        keyboardToggle.setAttribute("aria-expanded", "true");
        if (keyboardClose) keyboardClose.focus();
    }

    keyboardToggle?.addEventListener("click", toggleKeyboardPanel);
    keyboardClose?.addEventListener("click", () => closeKeyboardPanel());
    helpVoice?.addEventListener("click", startHelp);
    helpRepeat?.addEventListener("click", startHelp);

    function toggleColorPanel() {
        if (!colorPanel || !colorToggle) return;
        if (!colorPanel.hidden) {
            closeColorPanel();
            return;
        }
        closeKeyboardPanel(false);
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
        closeKeyboardPanel(false);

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

        if (event.defaultPrevented || event.isComposing || event.repeat) return;
        if (event.altKey && event.shiftKey && !event.ctrlKey && !event.metaKey && !event.getModifierState("AltGraph")) {
            const key = event.code;
            if (["KeyA", "KeyL", "KeyH"].includes(key)) {
                event.preventDefault();
                if (key === "KeyA") { if (panel.hidden) openPanel(); else closePanel(); }
                if (key === "KeyL") startReading();
                if (key === "KeyH") startHelp();
                return;
            }
        }
        if (event.key === "Escape" && !panel.hidden) {

            event.preventDefault();
            if (keyboardPanel && !keyboardPanel.hidden) {
                closeKeyboardPanel();
            } else if (colorPanel && !colorPanel.hidden) {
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
        [helpVoice, helpRepeat].forEach(button => {
            if (!button) return;
            button.setAttribute("aria-pressed", String(speechKind === "help"));
            button.classList.toggle("active", speechKind === "help");
        });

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

                active = speechKind === "reader";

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
        speechVersion++;
        readingActive = false;
        speechKind = null;
        if ("speechSynthesis" in window) window.speechSynthesis.cancel();
        updateButtons();
    }

    function speakText(text, kind) {
        if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
            showMessage("Tu navegador no admite lectura por voz. Usa el lector de pantalla de tu dispositivo.");
            return;
        }
        if (speechKind === kind) { stopReading(); showMessage("Lectura detenida."); return; }
        text = text.replace(/\s+/g, " ").trim();
        if (!text) { showMessage("No hay texto disponible para leer."); return; }
        stopReading();
        const version = speechVersion;
        speechKind = kind;
        readingActive = true;
        updateButtons();
        // Fragmentos cortos para evitar interrupciones en textos extensos.
        const words = text.split(" ");
        const chunks = [];
        let chunk = "";
        for (const word of words) {
            if (chunk && chunk.length + word.length > 220) { chunks.push(chunk); chunk = ""; }
            chunk += (chunk ? " " : "") + word;
        }
        if (chunk) chunks.push(chunk);
        const voices = window.speechSynthesis.getVoices();
        const voice = voices.find(v => v.lang.toLowerCase() === "es-co") || voices.find(v => v.lang.toLowerCase().startsWith("es"));
        let index = 0;
        function next() {
            if (version !== speechVersion) return;
            if (index >= chunks.length) { stopReading(); showMessage("Lectura finalizada."); return; }
            const speech = new SpeechSynthesisUtterance(chunks[index++]);
            speech.lang = "es-CO";
            speech.rate = 0.9;
            if (voice) speech.voice = voice;
            speech.onend = next;
            speech.onerror = event => {
                if (version !== speechVersion) return;
                stopReading();
                showMessage("Lectura interrumpida. Puedes volver a activarla.");
            };
            try { window.speechSynthesis.speak(speech); }
            catch (error) { stopReading(); showMessage("No se pudo iniciar la lectura."); }
        }
        showMessage(kind === "help" ? "Ayuda por voz activada." : "Narrador web activado.");
        next();
    }

    function startReading() {
        // No leer valores de formularios ni contraseñas.
        const content = document.querySelector("main") || document.body;
        const selection = window.getSelection();
        let text = "";
        if (selection && selection.rangeCount && !selection.isCollapsed) {
            const fragment = selection.getRangeAt(0).cloneContents();
            if (!fragment.querySelector("input, textarea, select, [contenteditable]")) text = selection.toString();
        }
        if (!text) {
            const copy = content.cloneNode(true);
            copy.querySelectorAll("#acc-widget, script, style, [hidden], [aria-hidden=true], input, textarea, select, [contenteditable]").forEach(el => el.remove());
            text = copy.textContent;
        }
        speakText(text, "reader");
    }

    function startHelp() {
        const platform = navigator.userAgentData?.platform || navigator.platform || "";
        const ua = navigator.userAgent || "";
        let system = "Consulta los ajustes de accesibilidad de tu dispositivo para activar su lector de pantalla.";
        if (/Android/i.test(ua)) system = "En Android, abre Ajustes, Accesibilidad y TalkBack.";
        else if (/iPhone|iPad|iPod/i.test(ua) || (/Mac/i.test(platform) && navigator.maxTouchPoints > 1)) system = "En iPhone o iPad, abre Ajustes, Accesibilidad y VoiceOver.";
        else if (/Win/i.test(platform)) system = "En Windows, presiona Windows, Control y Enter al mismo tiempo para activar o desactivar Narrador.";
        else if (/Mac/i.test(platform)) system = "En Mac, presiona Comando y F cinco para activar o desactivar VoiceOver.";
        speakText("Bienvenido a Autoescuela Suroeste. Para navegar sin ratón, presiona Tabulador para avanzar y Mayúsculas más Tabulador para retroceder. Presiona Enter para activar un enlace o botón, y la barra espaciadora para activar botones o casillas. Presiona Escape para cerrar el menú. Alt, Mayúsculas y A abre o cierra accesibilidad. Alt, Mayúsculas y L inicia o detiene el narrador web. Alt, Mayúsculas y H inicia o detiene esta ayuda. Si un atajo no funciona, utiliza Tabulador para encontrar el botón. " + system + " El narrador web lee texto; para navegar por los formularios utiliza el lector de pantalla de tu dispositivo.", "help");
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
        closeKeyboardPanel(false);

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
