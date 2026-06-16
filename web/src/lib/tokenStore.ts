// In-memory token store (no localStorage per project rules).
// Tokens are lost on page refresh — users must re-login.
let _accessToken: string | null = null;
let _refreshToken: string | null = null;

export const tokenStore = {
  getAccessToken: () => _accessToken,
  getRefreshToken: () => _refreshToken,
  setTokens: (access: string, refresh: string) => {
    _accessToken = access;
    _refreshToken = refresh;
  },
  clearTokens: () => {
    _accessToken = null;
    _refreshToken = null;
  },
};
