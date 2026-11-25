/** API DTOs contain JSON values only. JSON serialization also unwraps nested Vue
 * proxies that may remain inside a newly filtered reactive array. */
export function snapshotDto<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T
}
