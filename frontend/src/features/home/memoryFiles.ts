import type { Board } from "../board/api";
import type { Home, MemoryFile } from "./data";

/**
 * One file for each person there is something about, in the order of their names. In each:
 * what you told your agent about them, which is yours and can be forgotten; what they have put on their
 * board, which is read as it is now and so goes if you unlink; and when you next talk or meet.
 *
 * Nothing of theirs is copied into what is kept. It is only put side by side when the page is shown.
 */
export function memoryFilesOf(home: Home, board: Board | null): MemoryFile[] {
  const files = new Map<string, MemoryFile>();
  const fileOf = (personId: string, label: string): MemoryFile => {
    let file = files.get(personId);
    if (!file) {
      file = { id: personId, label, text: "", told: [], wrote: [], board: [] };
      files.set(personId, file);
    }
    return file;
  };

  for (const { id, personId, label, text, isWritten } of home.told) {
    const file = fileOf(personId, label);
    (isWritten ? file.wrote : file.told)?.push({ id, text });
  }
  for (const item of board?.shared ?? []) fileOf(item.person_id, item.nickname).board?.push(item);

  for (const friend of home.friends) {
    const file = files.get(friend.id);
    if (file && friend.nextCall) file.next = { at: friend.nextCall, isMeeting: Boolean(friend.isMeeting) };
  }
  return [...files.values()].sort((one, other) => one.label.localeCompare(other.label));
}

/** The files for the page: the real ones, then the samples, for as long as there are samples. */
export function filesForPage(home: Home, board: Board | null): MemoryFile[] {
  const real = memoryFilesOf(home, board);
  const kept = new Set(home.told.map((one) => one.id));
  // Whatever else there is: samples, and what a server that cannot list its memories showed in the chat.
  const rest = home.memories.filter((file) => !kept.has(file.id));
  return [...real, ...rest];
}
