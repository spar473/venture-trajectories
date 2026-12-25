import { useEffect, useRef } from "react";

/** Shows the data-tip text of whatever mark is under the pointer. Tables carry the same facts. */
export function Tooltip() {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const show = (e: PointerEvent) => {
      const tip = box.current;
      if (!tip) return;
      const mark = e.target instanceof Element ? e.target.closest<HTMLElement>("[data-tip]") : null;
      tip.style.opacity = mark ? "1" : "0";
      if (!mark) return;
      tip.textContent = mark.getAttribute("data-tip");
      const left = Math.min(window.innerWidth - tip.offsetWidth - 8, e.clientX + 12);
      const above = e.clientY - tip.offsetHeight - 14;
      tip.style.left = `${Math.max(8, left)}px`;
      tip.style.top = `${above > 8 ? above : e.clientY + 18}px`;
    };
    const hide = () => {
      if (box.current) box.current.style.opacity = "0";
    };
    addEventListener("pointermove", show);
    addEventListener("pointerdown", show);
    addEventListener("hashchange", hide);
    addEventListener("scroll", hide, { passive: true });
    return () => {
      removeEventListener("pointermove", show);
      removeEventListener("pointerdown", show);
      removeEventListener("hashchange", hide);
      removeEventListener("scroll", hide);
    };
  }, []);
  return <div id="tip" ref={box} aria-hidden="true" />;
}
