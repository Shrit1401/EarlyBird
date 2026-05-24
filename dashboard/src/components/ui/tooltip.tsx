import { HelpCircle } from "lucide-react";
import { cn } from "@/lib/utils";

export function HelpTip({ label, className }: { label: string; className?: string }) {
  return (
    <span className={cn("help-tip", className)} tabIndex={0} aria-label={label}>
      <HelpCircle size={15} />
      <span className="help-tip-content">{label}</span>
    </span>
  );
}
