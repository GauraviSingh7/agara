import { useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import type { Person } from "../thoughts/api";
import { AppNav } from "../../ui/AppNav";
import { RecordScreen } from "../thoughts/RecordScreen";
import { getFreeUntil } from "./api";

export interface LeaveNoteState {
  person: Person;
}

/** Om's record screen, opened from "No answer", with something ready to say. */
export function LeaveNote({ myName }: { myName: string }) {
  const state = useLocation().state as LeaveNoteState | null;
  const freeUntil = useFreeUntil();
  if (!state?.person) return <Navigate to="/" replace />;
  return (
    <>
      <AppNav />
      <RecordScreen person={state.person} myName={myName} missedCall={{ freeUntil }} />
    </>
  );
}

/** Asked when the note is opened, as a time kept on the card would go stale. The note doesn't wait
 * for it, and does without if it never comes. */
function useFreeUntil(): Date | undefined {
  const [freeUntil, setFreeUntil] = useState<Date>();
  useEffect(() => {
    getFreeUntil()
      .then(({ free_until }) => setFreeUntil(free_until ? new Date(free_until) : undefined))
      .catch(() => {});
  }, []);
  return freeUntil;
}
