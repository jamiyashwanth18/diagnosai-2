/**
 * Prefab DataForm: a form built from a field list. react-hook-form holds the values and a zod
 * schema made from the list checks them (`required`, `email`, `number`). It has no look of its
 * own: each part carries a `data-slot` and takes its classes from the slot theme (`./theme`).
 */
import * as React from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import type { FormField } from "./snippets";
import { slotClass } from "./theme";

export type DataFormSlot =
  | "root"
  | "field"
  | "label"
  | "input"
  | "select"
  | "textarea"
  | "checkbox"
  | "error"
  | "actions"
  | "submit"
  | "notice";

export type FormValues = Record<string, string | boolean>;

export interface DataFormProps {
  fields: FormField[];
  submitLabel?: string;
  successMessage?: string;
  defaultValues?: FormValues;
  onSubmit?: (values: FormValues) => void | Promise<void>;
  classNames?: Partial<Record<DataFormSlot, string>>;
}

const EMAIL = /^\S+@\S+\.\S+$/;
const isToggle = (f: FormField) => f.type === "checkbox" || f.type === "switch";

function rule(f: FormField): z.ZodTypeAny {
  if (isToggle(f)) {
    return f.required
      ? z.literal(true, { errorMap: () => ({ message: "Check this box to continue." }) })
      : z.boolean();
  }
  return z.string().superRefine((value, ctx) => {
    const v = value.trim();
    const message = !v
      ? f.required
        ? `Enter ${f.label.toLowerCase()}.`
        : ""
      : f.type === "email" && !EMAIL.test(v)
        ? "Enter a valid email address."
        : f.type === "number" && !Number.isFinite(Number(v))
          ? "Enter a number."
          : "";
    if (message) ctx.addIssue({ code: z.ZodIssueCode.custom, message });
  });
}

export function DataForm({
  fields,
  submitLabel = "Save",
  successMessage = "Saved.",
  defaultValues,
  onSubmit,
  classNames,
}: DataFormProps) {
  const cls = (slot: DataFormSlot) => slotClass("DataForm", slot, classNames);
  const uid = React.useId();
  const schema = React.useMemo(
    () => z.object(Object.fromEntries(fields.map((f) => [f.key, rule(f)]))),
    [fields],
  );
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      ...Object.fromEntries(
        fields.map((f) => [
          f.key,
          isToggle(f) ? false : f.type === "select" ? (f.options?.[0] ?? "") : "",
        ]),
      ),
      ...defaultValues,
    },
  });
  const { errors, isSubmitting, isSubmitSuccessful } = form.formState;
  const submit = form.handleSubmit(async (values) => {
    await onSubmit?.(values);
  });

  return (
    <form data-slot="root" className={cls("root")} onSubmit={submit} noValidate>
      {fields.map((f) => {
        const id = `${uid}-${f.key}`;
        const error = errors[f.key]?.message;
        const a11y = {
          id,
          "aria-invalid": Boolean(error),
          "aria-describedby": error ? `${id}-error` : undefined,
          ...form.register(f.key),
        };
        const label = (
          <label htmlFor={id} data-slot="label" className={cls("label")}>
            {f.label}
            {f.required ? " *" : ""}
          </label>
        );
        return (
          <div key={f.key} data-slot="field" className={cls("field")}>
            {isToggle(f) ? (
              <>
                <input
                  type="checkbox"
                  role={f.type === "switch" ? "switch" : undefined}
                  data-slot="checkbox"
                  className={cls("checkbox")}
                  {...a11y}
                />
                {label}
              </>
            ) : (
              <>
                {label}
                {f.type === "select" ? (
                  <select data-slot="select" className={cls("select")} {...a11y}>
                    {(f.options ?? []).map((o) => (
                      <option key={o} value={o}>
                        {o}
                      </option>
                    ))}
                  </select>
                ) : f.type === "textarea" ? (
                  <textarea
                    data-slot="textarea"
                    className={cls("textarea")}
                    placeholder={f.placeholder}
                    {...a11y}
                  />
                ) : (
                  <input
                    type={f.type === "number" ? "text" : (f.type ?? "text")}
                    inputMode={f.type === "number" ? "decimal" : undefined}
                    data-slot="input"
                    className={cls("input")}
                    placeholder={f.placeholder}
                    {...a11y}
                  />
                )}
              </>
            )}
            {error ? (
              <p id={`${id}-error`} role="alert" data-slot="error" className={cls("error")}>
                {String(error)}
              </p>
            ) : null}
          </div>
        );
      })}
      <div data-slot="actions" className={cls("actions")}>
        <button type="submit" data-slot="submit" className={cls("submit")} disabled={isSubmitting}>
          {isSubmitting ? "Please wait..." : submitLabel}
        </button>
        {isSubmitSuccessful && successMessage ? (
          <span role="status" data-slot="notice" className={cls("notice")}>
            {successMessage}
          </span>
        ) : null}
      </div>
    </form>
  );
}
