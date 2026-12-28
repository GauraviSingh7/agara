import { type FormEvent, useState } from "react";
import { Field } from "../../ui/Field";
import type { MyItem } from "./api";
import { useBoardWords } from "./words";

interface ReviewFormProps {
  item: MyItem;
  /** Who will see it. */
  note: string;
  isBusy: boolean;
  onSave: (rating: number | null, review: string | null) => void;
  onCancel: () => void;
}

/** Stars and a few words, both optional. It says who will see them before they are saved. */
export function ReviewForm({ item, note, isBusy, onSave, onCancel }: ReviewFormProps) {
  const words = useBoardWords();
  const [rating, setRating] = useState(item.rating);
  const [review, setReview] = useState(item.review ?? "");

  const submit = (event: FormEvent) => {
    event.preventDefault();
    onSave(rating, review.trim() || null);
  };

  return (
    <form className="stack" onSubmit={submit}>
      <div className="board__stars" role="group" aria-label={words.stars}>
        {[1, 2, 3, 4, 5].map((count) => (
          <button
            key={count}
            type="button"
            className="board__star"
            data-on={count <= (rating ?? 0) || undefined}
            aria-label={words.star(count)}
            aria-pressed={rating === count}
            // The same star again takes them away.
            onClick={() => setRating(rating === count ? null : count)}
          >
            ★
          </button>
        ))}
      </div>
      <Field label={words.review} note={note}>
        <textarea
          className="writing"
          value={review}
          maxLength={500}
          onChange={(event) => setReview(event.target.value)}
        />
      </Field>
      <div className="board-item__actions">
        <button type="submit" className="button button--main button--inline" disabled={isBusy}>
          {words.save}
        </button>
        <button type="button" className="button button--plain button--inline" onClick={onCancel}>
          {words.cancel}
        </button>
      </div>
    </form>
  );
}
