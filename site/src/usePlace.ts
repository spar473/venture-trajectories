import { type RefObject, useEffect, useRef } from "react";

/** A link opens a page at its top. Back and Forward return to where the reader was on it. */
export function usePlace(place: string, main: RefObject<HTMLElement | null>) {
  const now = useRef(place);
  const scrolled = useRef(new Map<string, number>());
  const byLink = useRef(false);
  const hash = useRef(location.hash);

  useEffect(() => {
    const remember = () => {
      if (location.hash === hash.current) scrolled.current.set(now.current, window.scrollY);
    };
    const click = (e: MouseEvent) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey) return;
      if (e.target instanceof Element && e.target.closest('a[href^="#/"]')) byLink.current = true;
    };
    addEventListener("scroll", remember, { passive: true });
    addEventListener("click", click, true);
    return () => {
      removeEventListener("scroll", remember);
      removeEventListener("click", click, true);
    };
  }, []);

  useEffect(() => {
    hash.current = location.hash;
    const linked = byLink.current;
    byLink.current = false;
    if (now.current === place) return;
    const left = now.current;
    now.current = place;
    const back = !linked && scrolled.current.has(place);
    window.scrollTo(0, back ? scrolled.current.get(place)! : 0);
    const followed = back ? main.current?.querySelector<HTMLElement>(`a[href="${left}"]`) : null;
    (followed ?? main.current?.querySelector("h1"))?.focus({ preventScroll: true });
  });
}
