import type { UploadKind, UploadOut } from "@/lib/types";

import { request } from "./client";

/**
 * Uploads a local image to Cloudinary through the backend. The file is stored under `<appId>/<kind>`.
 *
 * @param appId - 24-hex app id that owns the upload folder.
 * @param kind - Target folder: `"icons"` or `"screenshots"`.
 * @param file - Image file (PNG, JPEG, WebP, or GIF; max 5 MB).
 * @returns The hosted image `url` and the Cloudinary `publicId`.
 * @throws ApiError when the file type or size is rejected (415/413), or the upload fails (503 when Cloudinary is not configured).
 */
export async function uploadImage(
  appId: string,
  kind: UploadKind,
  file: File,
): Promise<UploadOut> {
  const body = new FormData();
  body.append("file", file);
  body.append("appId", appId);
  body.append("kind", kind);
  return request<UploadOut>("/api/uploads", { method: "POST", body });
}
