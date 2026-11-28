/**
 * @file Lógica de la interfaz de AI News Summarizer.
 */

"use strict";

const form = document.getElementById("news-form");
const output = document.getElementById("output");
const submitButton = document.getElementById("submit-button");

function setOutput(text) {
    output.textContent = text;
}

function showError(message) {
    output.textContent = "Error: " + message;
}

async function readError(response) {
    const data = await response.json().catch(() => ({}));
    return data.detail || "Failed to process the request.";
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(form);

    submitButton.disabled = true;
    setOutput("Buscando la última noticia...");

    try {
        const response = await fetch("/summarize_news/", { method: "POST", body: formData });
        if (!response.ok) {
            showError(await readError(response));
            return;
        }
        const data = await response.json();
        setOutput(
            "Titular: " + data.title + "\n" +
            "Categoría: " + data.category + "\n\n" +
            "Resumen:\n" + data.summary
        );
    } catch (error) {
        showError("Failed to process the request.");
    } finally {
        submitButton.disabled = false;
    }
});
