import { Navigate, useLocation } from "react-router-dom";
import type { Person } from "../thoughts/api";
import { RecordScreen } from "../thoughts/RecordScreen";

export interface LeaveNoteState {
  person: Person;
}

/** Om's record screen, opened from "No answer", with something ready to say. */
export function LeaveNote({ myName }: { myName: string }) {
  const state = useLocation().state as LeaveNoteState | null;
  if (!state?.person) return <Navigate to="/" replace />;
  return <RecordScreen person={state.person} myName={myName} missedCall={{}} />;
}
