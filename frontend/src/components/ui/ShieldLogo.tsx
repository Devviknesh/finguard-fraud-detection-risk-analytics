export function ShieldLogo({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="FinGuard Logo"
    >
      <path
        d="M20 3L6 8.5V19.2C6 27.9 11.9 35.8 20 38C28.1 35.8 34 27.9 34 19.2V8.5L20 3Z"
        className="fill-navy-900 dark:fill-sky-500/20 stroke-sky-400"
        strokeWidth="2"
      />
      <path
        d="M20 9L11.5 12.4V19.1C11.5 24.8 15.1 30 20 31.6C24.9 30 28.5 24.8 28.5 19.1V12.4L20 9Z"
        className="fill-sky-500/20 stroke-sky-300"
        strokeWidth="1.5"
      />
      <path
        d="M15.5 20L18.5 23L25 16.5"
        stroke="#38BDF8"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
