import * as Dialog from "@radix-ui/react-dialog";
import { useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";

interface Props {
  open: boolean;
  onClose: () => void;
  onApprove: (notes: string) => void;
  onReject: (notes: string) => void;
  ticker: string;
}

export function SignOffModal({ open, onClose, onApprove, onReject, ticker }: Props) {
  const [notes, setNotes] = useState("");
  const [action, setAction] = useState<"approve" | "reject" | null>(null);

  const handleConfirm = () => {
    if (action === "approve") onApprove(notes);
    else if (action === "reject") onReject(notes);
    setNotes("");
    setAction(null);
  };

  return (
    <Dialog.Root open={open} onOpenChange={(o) => !o && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/40 backdrop-blur-sm z-40" />
        <Dialog.Content className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 bg-white rounded-2xl shadow-2xl p-6 w-full max-w-md">
          <Dialog.Title className="text-lg font-bold text-gray-900 mb-1">
            Analyst Sign-Off — {ticker}
          </Dialog.Title>
          <Dialog.Description className="text-sm text-gray-500 mb-6">
            As the accountable analyst, your approval or rejection is final and logged to the audit trail.
          </Dialog.Description>

          <div className="flex gap-3 mb-5">
            <button
              onClick={() => setAction("approve")}
              className={`flex-1 flex items-center justify-center gap-2 py-3 rounded-xl border-2 transition-all text-sm font-medium ${
                action === "approve"
                  ? "border-green-500 bg-green-50 text-green-700"
                  : "border-gray-200 text-gray-600 hover:border-green-300"
              }`}
            >
              <CheckCircle2 size={18} />
              Approve
            </button>
            <button
              onClick={() => setAction("reject")}
              className={`flex-1 flex items-center justify-center gap-2 py-3 rounded-xl border-2 transition-all text-sm font-medium ${
                action === "reject"
                  ? "border-red-500 bg-red-50 text-red-700"
                  : "border-gray-200 text-gray-600 hover:border-red-300"
              }`}
            >
              <XCircle size={18} />
              Reject
            </button>
          </div>

          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder={action === "approve" ? "Optional approval notes..." : "Reason for rejection (required)..."}
            className="w-full text-sm border border-gray-200 rounded-xl p-3 resize-none focus:outline-none focus:border-blue-400 mb-5"
            rows={3}
          />

          <div className="flex gap-3">
            <button
              onClick={onClose}
              className="flex-1 py-2.5 text-sm text-gray-600 border border-gray-200 rounded-xl hover:bg-gray-50 transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleConfirm}
              disabled={!action || (action === "reject" && !notes.trim())}
              className={`flex-1 py-2.5 text-sm font-medium rounded-xl transition-colors disabled:opacity-40 ${
                action === "approve"
                  ? "bg-green-600 text-white hover:bg-green-700"
                  : "bg-red-600 text-white hover:bg-red-700"
              }`}
            >
              Confirm {action === "approve" ? "Approval" : action === "reject" ? "Rejection" : ""}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
