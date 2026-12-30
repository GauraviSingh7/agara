import { type FormEvent, useState } from "react";
import { Field } from "../../ui/Field";
import type { MyItem } from "./api";
import { useBoardWords } from "./words";

interface DedicationProps {
  item: MyItem;
  isBusy: boolean;
  onSave: (name: string | null) => void;
  onCancel: () => void;
}

/** Who it is for: a name in free words, such as Dadi. Whoever sees the item sees it. */
export function Dedication({ item, isBusy, onSave, onCancel }: DedicationProps) {
  const words = useBoardWords();
  const [name, setName] = useState(item.dedicated_to ?? "");

  const submit = (event: FormEvent) => {
    event.preventDefault();
    onSave(name.trim() || null);
  };

  return (
    <form className="stack" onSubmit={submit}>
      <Field label={words.dedicatedTo} note={words.dedicatedNote}>
        <input value={name} maxLength={60} autoFocus onChange={(event) => setName(event.target.value)} />
      </Field>
      <div className="board-item__actions">
        <button type="submit" className="button button--main button--inline" disabled={isBusy}>
          {words.save}
        </button>
        {item.dedicated_to && (
          <button type="button" className="button button--quiet button--inline" disabled={isBusy} onClick={() => onSave(null)}>
            {words.takeOff}
          </button>
        )}
        <button type="button" className="button button--plain button--inline" onClick={onCancel}>
          {words.cancel}
        </button>
      </div>
    </form>
  );
}
