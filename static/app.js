// AI Handwritten Assignment Studio Frontend Engine

let currentPages = [];
let currentPageIndex = 0;
let lastPdfUrl = "";

const SAMPLE_ASSIGNMENTS = {
    physics: `# Assignment: Electromagnetic Induction & Transformers

## 1. Principle of Mutual Induction
Q.1) State Faraday's Law of Electromagnetic Induction.
Faraday's First Law states that whenever a conductor is placed in a varying magnetic field, an electromotive force (EMF) is induced. If the conductor circuit is closed, a current is also induced, known as induced current.
Mathematical expression: E = -N * (dPhi / dt)
The negative sign represents Lenz's Law, indicating that the induced EMF always opposes the change in magnetic flux that produces it.

Q.2) What is a Transformer? Explain its primary components.
A transformer is a static electrical machine that transfers electrical energy between two or more circuits through electromagnetic induction. It is used to increase (step-up) or decrease (step-down) alternating voltages in electric power applications.
* Primary Winding: Receives energy from an AC source.
* Secondary Winding: Delivers energy to the load.
* Magnetic Core: Provides a low-reluctance magnetic path connecting both windings.

## 2. Key Advantages & Efficiency
Q.3) Why can transformers not operate on Direct Current (DC)?
When DC is applied to a transformer, the current is constant, meaning the magnetic flux is steady (dPhi/dt = 0). Since no changing magnetic flux is produced, no back EMF is induced. This causes extremely high current through the primary winding, leading to overheating or burning out the coil.`,

    cs: `# Assignment: Object-Oriented Programming (OOP)

## 1. Core Principles of Object-Oriented Design
Q.1) Define Encapsulation and explain why it is essential in software engineering.
Encapsulation is the technique of binding data variables and the methods that manipulate them into a single coherent class. It prevents outside unauthorized code from modifying internal states directly.
* Data Hiding: Internal representation is shielded from the public interface.
* Modularity: Changes to internal implementation do not break external dependencies.

Q.2) Differentiate between Method Overloading and Method Overriding.
Method overloading occurs when multiple methods in the same class share identical names but possess different parameter signatures. It is resolved at compile time.
Method overriding occurs when a derived subclass provides a specific implementation of a method already declared in its parent class, resolved dynamically at runtime.`,

    bio: `# Assignment: Cellular Respiration & Photosynthesis

## 1. Mechanism of Light Reactions
Q.1) What is Photophosphorylation and where does it occur?
Photophosphorylation is the biochemical synthesis of ATP from ADP and inorganic phosphate using solar radiant energy. It occurs within the thylakoid membranes of chloroplasts in plant cells.
* Photosystem II: Absorbs photons at 680 nm, exciting electrons.
* Electron Transport Chain: Creates a proton gradient across the thylakoid membrane.
* ATP Synthase: Harnesses the proton-motive force to synthesize ATP molecules.

Q.2) Compare Aerobic and Anaerobic Respiration in terms of ATP yield.
Aerobic respiration occurs in the presence of oxygen within the mitochondria, producing approximately 36 to 38 ATP molecules per glucose molecule. Anaerobic respiration (glycolysis and fermentation) proceeds without oxygen and produces only 2 net ATP molecules.`
};

document.addEventListener("DOMContentLoaded", () => {
    initTabs();
    initSettingsListeners();
    initActionButtons();

    // Set today's date
    const today = new Date();
    const dateFormatted = `${String(today.getDate()).padStart(2, '0')}/${String(today.getMonth() + 1).padStart(2, '0')}/${today.getFullYear()}`;
    document.getElementById("hdr-date").value = dateFormatted;
    document.getElementById("hdr-subject").value = "Physics - Magnetism";

    // Preload physics assignment
    loadSample("physics");
});

function initTabs() {
    const tabBtns = document.querySelectorAll(".tab-btn");
    tabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            tabBtns.forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach(tc => tc.classList.remove("active"));

            btn.classList.add("active");
            const tabId = btn.getAttribute("data-tab");
            document.getElementById(tabId).classList.add("active");
        });
    });
}

function initSettingsListeners() {
    const slider = document.getElementById("jitter-slider");
    const badge = document.getElementById("jitter-val");
    slider.addEventListener("input", () => {
        const val = parseFloat(slider.value);
        if (val === 0) badge.textContent = "0.0 (Robotic Neat)";
        else if (val <= 0.8) badge.textContent = `${val.toFixed(1)} (Neat Hand)`;
        else if (val <= 1.2) badge.textContent = `${val.toFixed(1)} (Natural Student)`;
        else badge.textContent = `${val.toFixed(1)} (Casual / Organic)`;
    });

    // Auto-update subject header when changing AI subject
    document.getElementById("ai-subject").addEventListener("input", (e) => {
        document.getElementById("hdr-subject").value = e.target.value;
    });
}

function initActionButtons() {
    // Generate with AI
    document.getElementById("btn-generate-ai").addEventListener("click", handleGenerateAI);

    // Refresh Preview
    document.getElementById("btn-render-preview").addEventListener("click", renderCurrentPreview);

    // Export PDF
    document.getElementById("btn-export-pdf").addEventListener("click", handleExportPdf);

    // Page Navigation
    document.getElementById("btn-prev-page").addEventListener("click", () => {
        if (currentPageIndex > 0) {
            currentPageIndex--;
            updatePageView();
        }
    });

    document.getElementById("btn-next-page").addEventListener("click", () => {
        if (currentPageIndex < currentPages.length - 1) {
            currentPageIndex++;
            updatePageView();
        }
    });

    // Print Button
    document.getElementById("btn-print").addEventListener("click", () => {
        if (lastPdfUrl) {
            const printWindow = window.open(lastPdfUrl, "_blank");
            printWindow.focus();
            printWindow.print();
        } else {
            handleExportPdf(true);
        }
    });
}

function loadSample(type) {
    if (SAMPLE_ASSIGNMENTS[type]) {
        document.getElementById("assignment-text").value = SAMPLE_ASSIGNMENTS[type];
        if (type === "physics") {
            document.getElementById("ai-subject").value = "Physics - Magnetism";
            document.getElementById("hdr-subject").value = "Physics - Magnetism";
        } else if (type === "cs") {
            document.getElementById("ai-subject").value = "Computer Science - OOP";
            document.getElementById("hdr-subject").value = "Computer Science - OOP";
        } else if (type === "bio") {
            document.getElementById("ai-subject").value = "Biology - Cell Physiology";
            document.getElementById("hdr-subject").value = "Biology - Cell Physiology";
        }
        renderCurrentPreview();
    }
}

async function handleGenerateAI() {
    const subject = document.getElementById("ai-subject").value.trim();
    const prompt = document.getElementById("ai-prompt").value.trim();

    if (!prompt) {
        alert("Please enter an assignment prompt or topic first!");
        return;
    }

    const spinner = document.getElementById("ai-spinner");
    const btnText = document.getElementById("ai-btn-text");
    const generateBtn = document.getElementById("btn-generate-ai");

    spinner.classList.add("active");
    btnText.textContent = "Writing Assignment...";
    generateBtn.disabled = true;

    try {
        const resp = await fetch("/api/generate-ai", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ prompt, subject })
        });
        const data = await resp.json();
        if (data.success && data.text) {
            document.getElementById("assignment-text").value = data.text;
            // Switch to editor tab
            document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach(tc => tc.classList.remove("active"));
            document.querySelector('[data-tab="editor-tab"]').classList.add("active");
            document.getElementById("editor-tab").classList.add("active");

            // Trigger render
            await renderCurrentPreview();
        }
    } catch (err) {
        console.error("AI Generation error:", err);
        alert("Failed to generate assignment with AI. Please check server or use custom text.");
    } finally {
        spinner.classList.remove("active");
        btnText.textContent = "✨ Generate Assignment with AI";
        generateBtn.disabled = false;
    }
}

function getSettingsPayload() {
    return {
        text: document.getElementById("assignment-text").value,
        font: document.getElementById("font-select").value,
        paper_style: document.getElementById("paper-select").value,
        ink_style: document.getElementById("ink-select").value,
        heading_ink: document.getElementById("heading-ink-select").value,
        jitter_level: parseFloat(document.getElementById("jitter-slider").value),
        date_text: document.getElementById("hdr-date").value,
        subject_text: document.getElementById("hdr-subject").value,
    };
}

async function renderCurrentPreview() {
    const payload = getSettingsPayload();
    if (!payload.text.trim()) {
        alert("Please enter assignment text to preview!");
        return;
    }

    const overlay = document.getElementById("loading-overlay");
    overlay.classList.add("active");

    try {
        const resp = await fetch("/api/render", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (data.success && data.previews) {
            currentPages = data.previews;
            currentPageIndex = 0;
            updatePageView();
        }
    } catch (err) {
        console.error("Render error:", err);
    } finally {
        overlay.classList.remove("active");
    }
}

function updatePageView() {
    if (!currentPages || currentPages.length === 0) return;

    const img = document.getElementById("preview-img");
    img.src = currentPages[currentPageIndex];

    const counter = document.getElementById("page-counter");
    counter.textContent = `Page ${currentPageIndex + 1} of ${currentPages.length}`;

    document.getElementById("btn-prev-page").disabled = (currentPageIndex === 0);
    document.getElementById("btn-next-page").disabled = (currentPageIndex === currentPages.length - 1);

    // Download PNG button
    const pngLink = document.getElementById("download-current-png");
    pngLink.href = currentPages[currentPageIndex];
    pngLink.download = `assignment_page_${currentPageIndex + 1}.jpg`;
}

async function handleExportPdf(autoPrint = false) {
    const payload = getSettingsPayload();
    const exportBtn = document.getElementById("btn-export-pdf");
    const origText = exportBtn.innerHTML;

    exportBtn.disabled = true;
    exportBtn.innerHTML = `<span>⏳ Compiling 300 DPI PDF...</span>`;

    try {
        const resp = await fetch("/api/export-pdf", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (data.success && data.pdf_url) {
            lastPdfUrl = data.pdf_url;
            if (autoPrint) {
                const w = window.open(data.pdf_url, "_blank");
                w.focus();
                w.print();
            } else {
                // Trigger download
                const link = document.createElement("a");
                link.href = data.pdf_url;
                link.download = data.filename || "handwritten_assignment.pdf";
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            }
        }
    } catch (err) {
        console.error("PDF export error:", err);
        alert("Failed to export PDF.");
    } finally {
        exportBtn.disabled = false;
        exportBtn.innerHTML = origText;
    }
}
