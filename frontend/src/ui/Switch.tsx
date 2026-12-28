import type { ReactNode } from "react";
import "./switch.css";

interface SwitchProps {
  isOn: boolean;
  onChange: (isOn: boolean) => void;
  /** What it says now. It may change with the switch, as "I want to watch it" and "I've watched it". */
  children: ReactNode;
  /** What it is called to a screen reader, when the words beside it say how it is set and not what it is for. */
  name?: string;
  isDisabled?: boolean;
}

/** An on and off switch with its words beside it. It is a real checkbox, said as a switch to a screen reader. */
export function Switch({ isOn, onChange, children, name, isDisabled = false }: SwitchProps) {
  return (
    <label className="switch">
      <input type="checkbox" role="switch" aria-label={name} checked={isOn} disabled={isDisabled} onChange={(event) => onChange(event.target.checked)} />
      <span className="switch__track" aria-hidden="true" />
      <span className="switch__text">{children}</span>
    </label>
  );
}
