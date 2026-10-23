import { useRef } from "react";

// A hidden PDF file input plus a function that opens it, so any button can
// start an upload.
export function usePdfPicker(onPick) {
  const ref = useRef(null);
  const input = (
    <input
      ref={ref}
      type="file"
      accept="application/pdf,.pdf"
      hidden
      onChange={(e) => {
        const file = e.target.files?.[0];
        e.target.value = ""; // lets the same file be chosen again after an error
        if (file) onPick(file);
      }}
    />
  );
  return [input, () => ref.current.click()];
}
