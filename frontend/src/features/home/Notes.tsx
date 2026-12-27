import { useWords } from "../../voice/words";
import type { Note } from "./data";

/** Small things your agent has noted down about people. */
export function Notes({ notes }: { notes: Note[] }) {
  const words = useWords().home;
  return (
    <section className="notes" aria-labelledby="notes-title">
      <h2 id="notes-title" className="title">
        {words.notes}
      </h2>
      <ul className="rows">
        {notes.map((note) => (
          <li key={note.id} className="row">
            <span className="row__title">{note.title}</span>
            <span className="note">{note.about}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
