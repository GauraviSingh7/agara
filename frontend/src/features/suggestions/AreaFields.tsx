import { Field } from "../../ui/Field";
import type { HomeArea } from "./api";
import { useSuggestionWords } from "./words";

// What the server takes: letters of any script with their marks, digits and a little punctuation,
// with at least one letter or digit.
const ALLOWED = "(?=.*[\\p{L}\\p{N}])[\\p{L}\\p{M}\\p{N} ,.\\-]*";

interface AreaFieldsProps {
  value: HomeArea;
  onChange: (changes: Partial<HomeArea>) => void;
  isRequired: boolean;
  /** Puts the cursor in the first field, where a tap opened them in order to type. */
  isFocused?: boolean;
}

/** The area and city someone is usually in, after the sentence that says what they are used for. */
export function AreaFields({ value, onChange, isRequired, isFocused }: AreaFieldsProps) {
  const words = useSuggestionWords().area;
  const input = (key: keyof HomeArea) => ({
    required: isRequired,
    maxLength: 60,
    pattern: ALLOWED,
    // The browser adds this to its own message when something else is typed.
    title: words.allowed,
    value: value[key] ?? "",
    onChange: (event: { target: { value: string } }) => onChange({ [key]: event.target.value }),
  });
  return (
    <>
      <p className="note">{words.private}</p>
      <Field label={words.area}>
        <input {...input("home_area")} autoFocus={isFocused} autoComplete="address-level3" />
      </Field>
      <Field label={words.city}>
        <input {...input("city")} autoComplete="address-level2" />
      </Field>
    </>
  );
}
