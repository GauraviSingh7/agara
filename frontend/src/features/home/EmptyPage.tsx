/** What a page says while there is nothing on it yet, in place of anything made up. */
export function EmptyPage({ title, body }: { title: string; body: string }) {
  return (
    <section className="empty">
      <h1 className="title">{title}</h1>
      <p className="lede">{body}</p>
    </section>
  );
}
