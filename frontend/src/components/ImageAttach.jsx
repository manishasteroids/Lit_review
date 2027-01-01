import React, { useRef, useState } from "react";

export const MAX_IMAGES = 4;

// Downscale in the browser so a screenshot is ~100-500 KB, not several MB.
export async function fileToImage(file) {
  if (!/^image\/(png|jpeg|webp|gif)$/.test(file.type)) {
    throw new Error("Only PNG, JPEG, WebP or GIF images can be attached.");
  }
  const bmp = await createImageBitmap(file);
  const scale = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
  const w = Math.max(1, Math.round(bmp.width * scale));
  const h = Math.max(1, Math.round(bmp.height * scale));
  const canvas = document.createElement("canvas");
  canvas.width = w; canvas.height = h;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, w, h);   // JPEG has no alpha
  ctx.drawImage(bmp, 0, 0, w, h);
  const dataUrl = canvas.toDataURL("image/jpeg", 0.85);
  return {
    id: `${Date.now()}-${Math.random()}`, name: file.name || "screenshot",
    dataUrl, media_type: "image/jpeg", data: dataUrl.split(",")[1],
  };
}

/** State + handlers for one attach-images field. `onError(msg|null)` reports problems. */
export function useImageAttach(onError = () => {}) {
  const [images, setImages] = useState([]);
  const fileRef = useRef(null);

  const addFiles = async (files) => {
    const list = Array.from(files || []).filter((f) => f.type.startsWith("image/"));
    if (!list.length) return;
    try {
      const room = MAX_IMAGES - images.length;
      if (room <= 0) { onError(`You can attach up to ${MAX_IMAGES} images.`); return; }
      const made = await Promise.all(list.slice(0, room).map(fileToImage));
      setImages((cur) => [...cur, ...made].slice(0, MAX_IMAGES));
      onError(null);
    } catch (e) {
      onError(e.message || "Couldn't read that image.");
    }
  };
  const onPaste = (e) => {
    const files = Array.from(e.clipboardData?.files || []).filter((f) => f.type.startsWith("image/"));
    if (files.length) { e.preventDefault(); addFiles(files); }
  };
  const dropProps = {
    onDragOver: (e) => { if (e.dataTransfer?.types?.includes("Files")) e.preventDefault(); },
    onDrop: (e) => { if (e.dataTransfer?.files?.length) { e.preventDefault(); addFiles(e.dataTransfer.files); } },
  };
  const payload = () => images.map(({ media_type, data }) => ({ media_type, data }));
  const clear = () => setImages([]);
  const remove = (id) => setImages((cur) => cur.filter((x) => x.id !== id));
  return { images, fileRef, addFiles, onPaste, dropProps, payload, clear, remove };
}

/** The 📎 button plus its hidden file input. */
export function AttachButton({ attach, disabled, style }) {
  return (
    <>
      <input ref={attach.fileRef} type="file" accept="image/png,image/jpeg,image/webp,image/gif" multiple hidden
        onChange={(e) => { attach.addFiles(e.target.files); e.target.value = ""; }} />
      <button type="button" className="hp-ghost" onClick={() => attach.fileRef.current?.click()}
        title="Attach screenshots or photos (you can also paste or drop them)"
        aria-label="Attach images" disabled={disabled || attach.images.length >= MAX_IMAGES}
        style={{ fontSize: 18, lineHeight: 1, padding: "0 10px", ...style }}>
        📎
      </button>
    </>
  );
}

/** Thumbnails with a remove button. */
export function ImageStrip({ attach }) {
  if (!attach.images.length) return null;
  return (
    <div style={{ display: "flex", gap: 8, flexWrap: "wrap", margin: "8px 0 2px" }}>
      {attach.images.map((im) => (
        <div key={im.id} style={{ position: "relative" }}>
          <img src={im.dataUrl} alt={im.name}
            style={{ height: 64, width: "auto", maxWidth: 120, objectFit: "cover", borderRadius: 8,
              border: "1px solid var(--line, rgba(0,0,0,.15))", display: "block" }} />
          <button type="button" aria-label={`Remove ${im.name}`} onClick={() => attach.remove(im.id)}
            style={{ position: "absolute", top: -6, right: -6, width: 20, height: 20, borderRadius: 10,
              border: "none", background: "#333", color: "#fff", fontSize: 12, lineHeight: "20px",
              padding: 0, cursor: "pointer" }}>×</button>
        </div>
      ))}
    </div>
  );
}

/** Text to add to a prompt once the images have been transcribed. */
export function withTranscription(prompt, count, text) {
  if (!text) return prompt;
  return `${prompt}\n\n[Attached image${count > 1 ? "s" : ""}, transcribed by Sift]\n${text}`;
}
