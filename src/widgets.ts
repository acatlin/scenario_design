/**
 * Small progressive enhancements: think-then-reveal exercises, copy buttons
 * for prompts, a prompt builder, and "done" badges on the home page. Each works on plain HTML
 * that is still readable with JavaScript turned off.
 */
import { readProgress, type KeyValueStore } from "./quiz-core.ts";

/**
 * Think first, then reveal. A `.reveal` block holds an optional `<textarea>`,
 * a `<button data-reveal>` and a `.reveal-answer` that starts hidden. When the
 * block sets `data-min-chars`, the button stays disabled until the learner has
 * written that much: producing an answer before seeing one is the point.
 */
export function mountReveals(doc: Document, store?: KeyValueStore): void {
  for (const block of doc.querySelectorAll<HTMLElement>(".reveal")) {
    const button = block.querySelector<HTMLButtonElement>("button[data-reveal]");
    const answer = block.querySelector<HTMLElement>(".reveal-answer");
    if (button === null || answer === null) {
      continue;
    }
    const textarea = block.querySelector<HTMLTextAreaElement>("textarea");
    const minChars = Number.parseInt(block.dataset["minChars"] ?? "0", 10) || 0;
    const storageKey = block.id === "" ? undefined : `sd4a:draft:${block.id}`;

    answer.hidden = true;
    button.hidden = false;

    const refresh = (): void => {
      const written = textarea?.value.trim().length ?? 0;
      button.disabled = textarea !== null && written < minChars;
    };

    if (textarea !== null) {
      if (storageKey !== undefined && store !== undefined) {
        try {
          const saved = store.getItem(storageKey);
          if (saved !== null) {
            textarea.value = saved;
          }
        } catch {
          // Storage is optional.
        }
      }
      textarea.addEventListener("input", () => {
        refresh();
        if (storageKey !== undefined && store !== undefined) {
          try {
            store.setItem(storageKey, textarea.value);
          } catch {
            // Storage is optional.
          }
        }
      });
    }

    button.addEventListener("click", () => {
      answer.hidden = false;
      button.hidden = true;
      answer.setAttribute("tabindex", "-1");
      answer.focus();
    });

    refresh();
  }
}

/** Add a Copy button to every `.prompt` block; it copies the text of its `<pre>`. */
export function mountCopyButtons(doc: Document, writeText: (text: string) => Promise<void>): void {
  for (const block of doc.querySelectorAll<HTMLElement>(".prompt")) {
    const pre = block.querySelector("pre");
    if (pre === null || block.querySelector(".copy-button") !== null) {
      continue;
    }
    const button = doc.createElement("button");
    button.type = "button";
    button.className = "copy-button";
    button.textContent = "Copy";
    button.addEventListener("click", () => {
      writeText(pre.textContent ?? "").then(
        () => {
          button.textContent = "Copied";
        },
        () => {
          button.textContent = "Select the text and copy it";
        },
      );
      const view = doc.defaultView;
      view?.setTimeout(() => {
        button.textContent = "Copy";
      }, 2500);
    });
    block.prepend(button);
  }
}

/** The text of an element, one paragraph per `<p>`, with runs of whitespace collapsed. */
function plainText(element: Element): string {
  const tidy = (text: string | null): string => (text ?? "").replace(/\s+/gu, " ").trim();
  const paragraphs = [...element.querySelectorAll("p")].map((paragraph) => tidy(paragraph.textContent));
  return paragraphs.length === 0 ? tidy(element.textContent) : paragraphs.filter((text) => text !== "").join("\n\n");
}

/**
 * Put a problem of the reader's choosing into a prompt. A `.prompt-builder`
 * names the `.prompt` block it fills (`data-for`) and the marker text inside
 * that block's `<pre>` which stands for the problem (`data-marker`). It holds
 * a `<textarea>` for the problem and, optionally, a `<select>` whose option
 * values are ids of elements on the page that contain ready-made problems.
 * The builder starts `hidden`, so that without JavaScript the reader simply
 * sees the prompt and replaces the marker by hand.
 */
export function mountPromptBuilders(doc: Document): void {
  for (const builder of doc.querySelectorAll<HTMLElement>(".prompt-builder")) {
    const pre = doc.getElementById(builder.dataset["for"] ?? "")?.querySelector("pre") ?? null;
    const textarea = builder.querySelector<HTMLTextAreaElement>("textarea");
    const marker = builder.dataset["marker"] ?? "";
    const template = pre?.textContent ?? "";
    if (pre === null || textarea === null || marker === "" || !template.includes(marker)) {
      continue;
    }
    const status = builder.querySelector<HTMLElement>("[data-status]");

    const render = (): void => {
      const problem = textarea.value.trim();
      // A function replacement, so that "$" in the problem is taken literally.
      pre.textContent = template.replace(marker, () => (problem === "" ? marker : problem));
      if (status !== null) {
        status.textContent =
          problem === ""
            ? "The prompt below still has a placeholder where the problem goes."
            : "The prompt below now contains your problem. Copy it into a new chat.";
      }
    };

    textarea.addEventListener("input", render);
    const select = builder.querySelector<HTMLSelectElement>("select");
    select?.addEventListener("change", () => {
      const source = select.value === "" ? null : doc.getElementById(select.value);
      textarea.value = source === null ? "" : plainText(source);
      render();
    });

    builder.hidden = false;
    render();
  }
}

/** Mark lesson cards whose quiz has been completed at least once. */
export function markCompletedLessons(doc: Document, store: KeyValueStore): void {
  const progress = readProgress(store);
  for (const card of doc.querySelectorAll<HTMLElement>("[data-quiz-id]")) {
    const entry = progress[card.dataset["quizId"] ?? ""];
    if (entry === undefined) {
      continue;
    }
    card.dataset["done"] = "true";
    const badge = card.querySelector(".done-badge");
    if (badge !== null) {
      badge.textContent = `Quiz done: best ${entry.best} of ${entry.total}`;
    }
  }
}
