/**
 * Prefab AuthForm: sign in, register, reset password and one-time code. react-hook-form holds
 * the fields and a zod schema for each mode checks them. It has no look of its own: each part
 * carries a `data-slot` and takes its classes from the slot theme (`./theme`).
 */
import * as React from "react";
import { useForm } from "react-hook-form";
import type { FieldErrors, UseFormRegisterReturn } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import { slotClass } from "./theme";

export type AuthFormSlot =
  | "root"
  | "title"
  | "form"
  | "field"
  | "label"
  | "input"
  | "error"
  | "submit"
  | "sso"
  | "ssoButton"
  | "link"
  | "notice";

export type AuthMode = "signin" | "register" | "reset" | "code";

export interface AuthValues {
  name?: string;
  email?: string;
  password?: string;
  code?: string;
  consent?: boolean;
}

export interface AuthFormProps {
  providers?: string[];
  requireMfa?: boolean;
  allowRegister?: boolean;
  onSubmit?: (mode: AuthMode | "sso", values: AuthValues) => void | Promise<void>;
  onDone?: () => void;
  classNames?: Partial<Record<AuthFormSlot, string>>;
}

const email = z.string().regex(/^\S+@\S+\.\S+$/, "Enter a valid email address.");
const passwordRule = z.string().min(8, "Use at least 8 characters.");
const SCHEMAS: Record<AuthMode, z.ZodTypeAny> = {
  signin: z.object({ email, password: passwordRule }),
  register: z.object({
    name: z.string().trim().min(1, "Enter your name."),
    email,
    password: passwordRule,
    consent: z.literal(true, { errorMap: () => ({ message: "Accept the terms to continue." }) }),
  }),
  reset: z.object({ email }),
  code: z.object({ code: z.string().regex(/^\d{6}$/, "Enter the 6-digit code.") }),
};

const TITLES: Record<AuthMode | "done", string> = {
  signin: "Sign in",
  register: "Create your account",
  reset: "Reset your password",
  code: "Enter your code",
  done: "You are in",
};
const SUBMIT: Record<AuthMode, string> = {
  signin: "Sign in",
  register: "Create account",
  reset: "Send link",
  code: "Verify",
};

export function AuthForm({
  providers = [],
  requireMfa = true,
  allowRegister = true,
  onSubmit,
  onDone,
  classNames,
}: AuthFormProps) {
  const cls = (slot: AuthFormSlot) => slotClass("AuthForm", slot, classNames);
  const uid = React.useId();
  const [mode, setMode] = React.useState<AuthMode | "done">("signin");
  const [notice, setNotice] = React.useState("");
  const form = useForm<AuthValues>({
    // The schema follows the mode; react-hook-form reads the newest resolver on each submit.
    resolver: mode === "done" ? undefined : zodResolver(SCHEMAS[mode]),
    defaultValues: { name: "", email: "", password: "", code: "", consent: false },
  });
  const errors: FieldErrors<AuthValues> = form.formState.errors;
  const busy = form.formState.isSubmitting;

  const go = (next: AuthMode | "done", message = "") => {
    form.clearErrors();
    setNotice(message);
    setMode(next);
    if (next === "done") onDone?.();
  };

  const submit = form.handleSubmit(async (values) => {
    if (mode === "done") return;
    await onSubmit?.(mode, values);
    if (mode === "signin" && requireMfa) go("code", "We sent a code to " + values.email + ".");
    else if (mode === "reset") go("signin", "We sent a link to your email.");
    else go("done");
  });

  const field = (
    key: keyof AuthValues,
    label: string,
    input: React.InputHTMLAttributes<HTMLInputElement>,
  ) => {
    const id = `${uid}-${key}`;
    const error = errors[key]?.message;
    const reg: UseFormRegisterReturn = form.register(key);
    return (
      <div data-slot="field" className={cls("field")}>
        <label htmlFor={id} data-slot="label" className={cls("label")}>
          {label}
        </label>
        <input
          id={id}
          data-slot="input"
          className={cls("input")}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? `${id}-error` : undefined}
          {...input}
          {...reg}
        />
        {error ? (
          <p id={`${id}-error`} role="alert" data-slot="error" className={cls("error")}>
            {error}
          </p>
        ) : null}
      </div>
    );
  };

  const consentError = errors.consent?.message;
  return (
    <div data-slot="root" className={cls("root")}>
      <h2 data-slot="title" className={cls("title")}>
        {TITLES[mode]}
      </h2>
      {notice ? (
        <p role="status" data-slot="notice" className={cls("notice")}>
          {notice}
        </p>
      ) : null}
      {mode === "done" ? (
        <p role="status" data-slot="notice" className={cls("notice")}>
          Signed in as {form.getValues("email") || "your account"}.
        </p>
      ) : (
        <form data-slot="form" className={cls("form")} onSubmit={submit} noValidate>
          {mode === "register" ? field("name", "Full name", { autoComplete: "name" }) : null}
          {mode !== "code"
            ? field("email", "Email", { type: "email", autoComplete: "email" })
            : null}
          {mode === "signin" || mode === "register"
            ? field("password", "Password", {
                type: "password",
                autoComplete: mode === "register" ? "new-password" : "current-password",
              })
            : null}
          {mode === "code"
            ? field("code", "6-digit code", {
                inputMode: "numeric",
                maxLength: 6,
                autoComplete: "one-time-code",
              })
            : null}
          {mode === "register" ? (
            <div data-slot="field" className={cls("field")}>
              <label htmlFor={`${uid}-consent`} data-slot="label" className={cls("label")}>
                <input
                  id={`${uid}-consent`}
                  type="checkbox"
                  aria-invalid={Boolean(consentError)}
                  aria-describedby={consentError ? `${uid}-consent-error` : undefined}
                  {...form.register("consent")}
                />{" "}
                I accept the terms and the privacy notice.
              </label>
              {consentError ? (
                <p
                  id={`${uid}-consent-error`}
                  role="alert"
                  data-slot="error"
                  className={cls("error")}
                >
                  {consentError}
                </p>
              ) : null}
            </div>
          ) : null}
          <button type="submit" data-slot="submit" className={cls("submit")} disabled={busy}>
            {busy ? "Please wait..." : SUBMIT[mode]}
          </button>
        </form>
      )}
      {mode === "signin" && providers.length > 0 ? (
        <div data-slot="sso" className={cls("sso")}>
          {providers.map((p) => (
            <button
              key={p}
              type="button"
              data-slot="ssoButton"
              className={cls("ssoButton")}
              onClick={async () => {
                await onSubmit?.("sso", {});
                go("done");
              }}
            >
              Continue with {p}
            </button>
          ))}
        </div>
      ) : null}
      {mode === "signin" ? (
        <>
          <button
            type="button"
            data-slot="link"
            className={cls("link")}
            onClick={() => go("reset")}
          >
            Forgot password?
          </button>
          {allowRegister ? (
            <button
              type="button"
              data-slot="link"
              className={cls("link")}
              onClick={() => go("register")}
            >
              Create account
            </button>
          ) : null}
        </>
      ) : mode !== "done" ? (
        <button type="button" data-slot="link" className={cls("link")} onClick={() => go("signin")}>
          Back to sign in
        </button>
      ) : null}
    </div>
  );
}
