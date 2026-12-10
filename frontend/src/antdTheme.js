// Ant Design theme from the app's design tokens. Only the rollout slider uses Ant Design, so
// the ConfigProvider lives beside it (RolloutSlider) and Ant Design loads with that page
// instead of on every page, including login.

let cached = null;

export function antdTheme() {
  if (cached) return cached;
  const rootStyles = getComputedStyle(document.documentElement);
  const token = (name) => {
    const value = rootStyles.getPropertyValue(name).trim();
    if (!value) {
      throw new Error(`Missing design token: ${name}`);
    }
    return value;
  };
  cached = {
    token: {
      colorPrimary: token("--action-primary"),
      colorPrimaryHover: token("--action-primary-hover"),
      colorInfo: token("--status-info-marker"),
      colorSuccess: token("--status-ok-marker"),
      colorWarning: token("--status-warn-marker"),
      colorError: token("--status-danger-marker"),
      colorText: token("--text-primary"),
      colorTextSecondary: token("--text-secondary"),
      colorBgLayout: token("--surface-page"),
      colorBgContainer: token("--surface-card"),
      fontFamily: token("--font-body"),
      borderRadius: 3,
    },
    components: {
      Button: { borderRadius: 3 },
      Select: { borderRadius: 3 },
      Table: { borderRadius: 4, headerBorderRadius: 4 },
    },
  };
  return cached;
}
