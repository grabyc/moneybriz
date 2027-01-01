// Links an input to its help and error, so screen readers announce them together.
export function describe(field: string, errors: Record<string, string>) {
  return {
    'aria-invalid': Boolean(errors[field]),
    'aria-describedby': `${field}-help ${field}-error`,
  }
}
