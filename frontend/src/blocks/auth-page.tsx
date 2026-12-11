/**
 * Block T1: sign in, register, reset password, one-time code. The form is the `AuthForm`
 * prefab, so it takes its classes from the design's slot theme like every other screen. This
 * block adds the product name and the tagline around it, and the skin sets the page canvas.
 * The sign in is a stub: a generated app replaces it with a call. `navigate` comes from the
 * host and opens `homeRoute` once the user is in.
 */
import * as React from "react";

import { AuthForm } from "./auth-form";
import { BlockFrame } from "./skin";
import type { Skin } from "./skin";
import type { Navigate } from "./types";

export interface AuthPageProps {
  product: string;
  tagline?: string;
  providers?: string[];
  requireMfa?: boolean;
  allowRegister?: boolean;
  homeRoute?: string;
  skin?: Skin;
  navigate?: Navigate;
}

export function AuthPage({
  product,
  tagline = "",
  providers = [],
  requireMfa = true,
  allowRegister = true,
  homeRoute,
  skin,
  navigate,
}: AuthPageProps) {
  return (
    <BlockFrame skin={skin} className="flex min-h-[640px] items-center justify-center p-6">
      <div data-slot="auth-card" className="w-full max-w-md space-y-4">
        <header>
          <p className="text-sm font-semibold" style={{ color: "var(--brand-primary)" }}>
            {product}
          </p>
          {tagline ? (
            <p className="text-sm" style={{ fontFamily: "var(--brand-font-heading)" }}>
              {tagline}
            </p>
          ) : null}
        </header>
        <AuthForm
          providers={providers}
          requireMfa={requireMfa}
          allowRegister={allowRegister}
          onDone={() => {
            if (homeRoute && navigate) navigate(homeRoute);
          }}
        />
      </div>
    </BlockFrame>
  );
}
