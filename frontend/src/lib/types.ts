// TypeScript mirrors of the backend Pydantic DTOs (backend/app/schemas).

export interface Image {
  url: string;
  publicId?: string | null;
  alt?: string | null;
}

export interface Screenshot {
  url: string;
  publicId?: string | null;
  caption?: string | null;
  order?: number;
}

export interface StoreLink {
  platform: "ios" | "android" | "web" | string;
  url: string;
  verified?: boolean;
}

export interface CategoryOut {
  id: string;
  slug: string;
  name: string;
  icon: string;
  order: number;
  parentId?: string | null;
}

/** Public creator summary attached to an app. Derived from the creator's user profile; never includes email. */
export interface AppCreatorOut {
  id: string;
  displayName: string;
}

export interface Vibe {
  tools: string[];
  models: string[];
  db: string[];
  stack: string[];
  buildTimeHours?: number | null;
  description?: string | null;
  promptsUrl?: string | null;
}

export interface Pricing {
  model: "free" | "freemium" | "paid" | "subscription" | string;
  priceText?: string | null;
}

/** Publication state of an app; mirrors the backend `AppStatus` Literal. */
export type AppStatus =
  | "pending-create"
  | "pending-update"
  | "pending-delete"
  | "published"
  | "rejected"
  | "unlisted"
  | "dead_link";

export interface AppCardOut {
  id: string;
  slug: string;
  name: string;
  tagline: string;
  logo: Image;
  platforms: string[];
  status: AppStatus;
  primaryCategory: CategoryOut | null;
  categoryIds: string[];
  pricingModel: string;
}

export interface AppDetailOut {
  id: string;
  slug: string;
  name: string;
  nameLocalized?: LocalizedStrPayload | null;
  tagline: string;
  taglineLocalized?: LocalizedStrPayload | null;
  description: string;
  descriptionLocalized?: LocalizedStrPayload | null;
  logo: Image;
  screenshots: Screenshot[];
  videoUrl: string | null;
  links: StoreLink[];
  platforms: string[];
  creator: AppCreatorOut | null;
  primaryCategory: CategoryOut | null;
  categories: CategoryOut[];
  tags: string[];
  vibe: Vibe;
  pricing: Pricing;
  languages: string[];
  targetAudience: string | null;
  featured: boolean;
  status: AppStatus;
  publishedAt: string | null;
  createdAt: string;
  updatedAt: string;
}

// ---- POST payloads (accept localized objects) ----

export interface LocalizedStrPayload {
  /** Mandatory main locale (e.g. "en") plus any additional locale keys. */
  [locale: string]: string | undefined;
}

export interface CategoryInPayload {
  slug: string;
  name: LocalizedStrPayload;
  icon: string;
  order: number;
  parentId?: string | null;
}

/** Image folder kinds accepted by the upload endpoint. */
export type UploadKind = "icons" | "screenshots";

/** Response of an image upload; `url` is stored on the app. */
export interface UploadOut {
  url: string;
  publicId: string;
}

export interface AppInPayload {
  /** Client-chosen app id, so uploads can be filed before the app is saved. */
  id?: string;
  name: LocalizedStrPayload;
  tagline: LocalizedStrPayload;
  description: LocalizedStrPayload;
  logo: Image;
  screenshots: { url: string; caption?: string; order: number }[];
  links: { platform: string; url: string; verified: boolean }[];
  primaryCategoryId: string;
  categoryIds: string[];
  tags: string[];
  vibe: {
    tools: string[];
    models: string[];
    db: string[];
    stack: string[];
    buildTimeHours?: number;
  };
  pricing: { model: string; priceText?: string };
  languages: string[];
  featured: boolean;
  status: AppStatus;
}

/** Partial update; only provided fields are sent. */
export type AppUpdatePayload = Partial<AppInPayload>;

/** Owner edit payload: content fields only. `status` and `featured` are admin-controlled and excluded. */
export type AppOwnerUpdatePayload = Partial<
  Omit<AppInPayload, "id" | "slug" | "status" | "featured">
>;

// ---- Auth and account (mirrors backend/app/schemas/user.py and auth.py) ----

/** Signed-in user returned by the auth endpoints. Hashes and lockout state are never included. */
/** Number of apps awaiting admin approval. */
export interface PendingCountOut {
  count: number;
}

export interface UserOut {
  id: string;
  email: string;
  display_name: string;
  avatar_url: string | null;
  preferred_locale: string;
  is_admin: boolean;
  email_verified: boolean;
  can_create_apps: boolean;
}

export interface RegisterInPayload {
  email: string;
  password: string;
}

export interface LoginInPayload {
  email: string;
  password: string;
}

/** Profile fields a user may change; omitted fields are left unchanged. */
export interface UserUpdatePayload {
  display_name?: string;
  avatar_url?: string | null;
  preferred_locale?: "en" | "he";
}

/** Generic acknowledgement returned by email and password token endpoints. */
export interface OkOut {
  ok: boolean;
}

/** Payload of the public contact form. */
export interface ContactInPayload {
  name: string;
  email: string;
  message: string;
}

