"use client";

import { useTranslations } from "next-intl";
import type { ChangeEvent } from "react";
import { useRef, useState } from "react";

import { ApiError, uploadImage } from "@/lib/api";
import type { UploadKind } from "@/lib/types";

import { addBtnCls, errorCls } from "./formPrimitives";

/** File types accepted by the upload endpoint. */
const ACCEPT = "image/png,image/jpeg,image/webp,image/gif";

/**
 * Browse button that uploads a local image and reports the hosted URL.
 *
 * @param appId - App id that owns the upload folder.
 * @param kind - Target folder: `"icons"` or `"screenshots"`.
 * @param onUploaded - Called with the hosted image URL after a successful upload.
 */
export function ImageUploadButton({
  appId,
  kind,
  onUploaded,
}: {
  appId: string;
  kind: UploadKind;
  onUploaded: (url: string) => void;
}) {
  const t = useTranslations("admin.form");
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;

    setUploading(true);
    setError(null);
    try {
      const { url } = await uploadImage(appId, kind, file);
      onUploaded(url);
    } catch (err) {
      setError(err instanceof ApiError && err.message ? err.message : t("uploadFailed"));
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="mt-2 space-y-1">
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPT}
        className="hidden"
        onChange={handleChange}
      />
      <button
        type="button"
        className={addBtnCls}
        disabled={uploading}
        onClick={() => inputRef.current?.click()}
      >
        {uploading ? t("uploading") : t("browse")}
      </button>
      {error && <p className={errorCls}>{error}</p>}
    </div>
  );
}
