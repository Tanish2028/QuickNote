const form = document.querySelector("#note-form");
const input = document.querySelector("#note-input");
const list = document.querySelector("#notes-list");
const statusText = document.querySelector("#status");
const countText = document.querySelector("#note-count");
const submitButton = form.querySelector("button");

function setStatus(message, isError = false) {
  statusText.textContent = message;
  statusText.classList.toggle("error", isError);
}

function formatDate(value) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(`${value}Z`));
}

function renderNotes(notes) {
  countText.textContent = notes.length;
  list.innerHTML = "";

  if (notes.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "No notes saved yet.";
    list.append(empty);
    return;
  }

  for (const note of notes) {
    const article = document.createElement("article");
    article.className = "note-card";

    const content = document.createElement("p");
    content.textContent = note.content;

    const time = document.createElement("time");
    time.dateTime = note.created_at;
    time.textContent = formatDate(note.created_at);

    article.append(content, time);
    list.append(article);
  }
}

async function loadNotes() {
  const response = await fetch("/api/notes");
  if (!response.ok) {
    throw new Error("Could not load notes.");
  }

  const data = await response.json();
  renderNotes(data.notes);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const content = input.value.trim();
  if (!content) {
    setStatus("Write a note first.", true);
    input.focus();
    return;
  }

  submitButton.disabled = true;
  setStatus("Saving...");

  try {
    const response = await fetch("/api/notes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Could not save note.");
    }

    input.value = "";
    setStatus("Saved.");
    await loadNotes();
    input.focus();
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    submitButton.disabled = false;
  }
});

loadNotes().catch((error) => {
  setStatus(error.message, true);
});
