// Stub answers of the API client for unit tests, in the exact shape the client returns:
//
//   vi.mocked(api.GET).mockResolvedValue(apiOk({ username: "ana", followersCount: 2 }));
//   vi.mocked(api.POST).mockResolvedValueOnce(apiError({ detail: "Taken" }, 409));
//
// The client answers `{ data, response }` on success and `{ error, response }` on failure.
// The other key is absent, not `undefined`: a stub that writes `error: undefined` or
// `data: undefined`, or leaves out `response`, fails the type check. The data is still
// checked against the API's types, so a wrong field or value fails as it should.
export function apiOk<T>(data: T, status = 200): { data: T; response: Response } {
  return { data, response: new Response(null, { status }) };
}

export function apiError<E>(error: E, status = 400): { error: E; response: Response } {
  return { error, response: new Response(null, { status }) };
}
