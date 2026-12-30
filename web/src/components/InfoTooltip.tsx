import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { InfoIcon } from './Icons.tsx';

interface InfoTooltipProps {
  content: string;
  ariaLabel: string;
  title?: string;
  triggerText?: string;
  align?: 'left' | 'right' | 'center';
  darkSurface?: boolean;
}

export function InfoTooltip({
  content,
  ariaLabel,
  title,
  triggerText,
  align = 'left',
  darkSurface = false,
}: InfoTooltipProps) {
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [pinned, setPinned] = useState(false);
  const wrapRef = useRef<HTMLSpanElement | null>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const popoverRef = useRef<HTMLSpanElement | null>(null);
  const tipId = useId();

  const open = hovered || focused || pinned;

  useLayoutEffect(() => {
    if (!open) return;

    const positionPopover = () => {
      const trigger = triggerRef.current;
      const el = popoverRef.current;
      if (!trigger || !el) return;

      const pad = 8;
      const gap = 8;
      const flipMargin = 12;
      const vw = Math.min(window.innerWidth, document.documentElement.clientWidth || window.innerWidth);
      const vh = Math.min(window.innerHeight, document.documentElement.clientHeight || window.innerHeight);

      el.style.left = '0px';
      el.style.top = '0px';

      const triggerRect = trigger.getBoundingClientRect();
      const popRect = el.getBoundingClientRect();
      const popWidth = popRect.width;
      const popHeight = popRect.height;

      const computeCoords = (w: number, h: number) => {
        const shouldFlipAbove = triggerRect.bottom + h + flipMargin > vh;
        let top: number;
        let placement: 'top' | 'bottom';

        if (shouldFlipAbove) {
          const spaceAbove = triggerRect.top - pad;
          const spaceBelow = vh - triggerRect.bottom - pad;
          if (triggerRect.top - h - gap >= pad || spaceAbove >= spaceBelow) {
            top = triggerRect.top - h - gap;
            placement = 'top';
          } else {
            top = triggerRect.bottom + gap;
            placement = 'bottom';
          }
        } else {
          top = triggerRect.bottom + gap;
          placement = 'bottom';
        }

        const maxTop = Math.max(pad, vh - h - pad);
        top = Math.min(Math.max(pad, top), maxTop);

        let left: number;
        if (align === 'right') {
          left = triggerRect.right - w;
        } else if (align === 'center') {
          left = triggerRect.left + triggerRect.width / 2 - w / 2;
        } else {
          left = triggerRect.left;
        }

        const maxLeft = Math.max(pad, vw - w - pad);
        left = Math.min(Math.max(pad, left), maxLeft);

        return { left: Math.round(left), top: Math.round(top), placement };
      };

      const initial = computeCoords(popWidth, popHeight);
      el.style.left = `${initial.left}px`;
      el.style.top = `${initial.top}px`;
      el.dataset.placement = initial.placement;
      el.style.visibility = 'visible';

      // Second-pass clamp in case subpixel wrapping altered dimensions after positioning
      const after = el.getBoundingClientRect();
      if (after.bottom > vh - pad || after.top < pad || after.right > vw - pad || after.left < pad) {
        const clamped = computeCoords(after.width, after.height);
        el.style.left = `${clamped.left}px`;
        el.style.top = `${clamped.top}px`;
        el.dataset.placement = clamped.placement;
      }
    };

    window.dispatchEvent(new CustomEvent('thermoab-tooltip-open', { detail: tipId }));
    positionPopover();
    window.addEventListener('resize', positionPopover);
    window.addEventListener('scroll', positionPopover, true);
    return () => {
      window.removeEventListener('resize', positionPopover);
      window.removeEventListener('scroll', positionPopover, true);
    };
  }, [open, align, content, title, tipId]);

  useEffect(() => {
    if (!open) return;
    const handleOther = (e: Event) => {
      if ((e as CustomEvent<string>).detail !== tipId) {
        setPinned(false);
        setHovered(false);
        setFocused(false);
      }
    };
    const handleOutside = (e: MouseEvent | TouchEvent) => {
      const target = e.target as Node | null;
      const insideWrap = wrapRef.current?.contains(target) ?? false;
      const insidePopover = popoverRef.current?.contains(target) ?? false;
      if (!insideWrap && !insidePopover) {
        setPinned(false);
        setHovered(false);
        setFocused(false);
      }
    };
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setPinned(false);
        setHovered(false);
        setFocused(false);
      }
    };
    window.addEventListener('thermoab-tooltip-open', handleOther);
    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('click', handleOutside);
    document.addEventListener('keydown', handleKey);
    return () => {
      window.removeEventListener('thermoab-tooltip-open', handleOther);
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('click', handleOutside);
      document.removeEventListener('keydown', handleKey);
    };
  }, [open, tipId]);

  const triggerClass = [
    'info-trigger',
    triggerText ? 'info-trigger-with-text' : '',
    darkSurface ? 'info-trigger-dark' : '',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <span
      ref={wrapRef}
      className="info-popover-wrap"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={(e) => {
        const next = e.relatedTarget as Node | null;
        if (!wrapRef.current?.contains(next) && !popoverRef.current?.contains(next)) {
          setFocused(false);
        }
      }}
    >
      <button
        ref={triggerRef}
        type="button"
        className={triggerClass}
        aria-label={ariaLabel}
        aria-expanded={open}
        aria-describedby={open ? tipId : undefined}
        onClick={(e) => {
          e.stopPropagation();
          if (pinned) {
            setPinned(false);
            setHovered(false);
            setFocused(false);
          } else {
            setPinned(true);
          }
        }}
      >
        {triggerText && <span>{triggerText}</span>}
        <InfoIcon />
      </button>
      {open &&
        typeof document !== 'undefined' &&
        createPortal(
          <span
            ref={popoverRef}
            id={tipId}
            className="info-popover"
            role="tooltip"
            style={{ visibility: 'hidden' }}
          >
            {title && <strong className="info-popover-title">{title}</strong>}
            {content}
          </span>,
          document.body,
        )}
    </span>
  );
}
