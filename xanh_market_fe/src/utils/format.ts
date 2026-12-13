const currency = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' })
export const formatPrice = (value: string | number) => currency.format(Number(value))
export const formatTime = (value: string) => new Intl.DateTimeFormat('vi-VN', { dateStyle: 'short', timeStyle: 'short' }).format(new Date(value))
export function localDateTime(value: string) {
  const date = new Date(value)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 23)
}
