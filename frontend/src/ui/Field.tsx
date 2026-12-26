import type { ReactNode } from "react";

interface FieldProps {
  label: string;
  note?: string;
  /** The control itself: an input or a select. It is styled by its place inside the field. */
  children: ReactNode;
}

/** A label, a control and a line of help, wired together by being one label. */
export function Field({ label, note, children }: FieldProps) {
  return (
    <label className="field">
      <span className="field__label">{label}</span>
      {children}
      {note && <span className="note">{note}</span>}
    </label>
  );
}
