export const appVariants = {
  her: {
    entry: "for-her/index.html",
    appId: "com.wdac4x.mochitree.her",
    appName: "မင်းအတွက်",
    productName: "Mochi For Her",
    fileSlug: "for-her"
  },
  friends: {
    entry: "friends.html",
    appId: "com.wdac4x.mochitree.friends",
    appName: "Mochi Friends",
    productName: "Mochi Friends",
    fileSlug: "friends"
  },
  heart: {
    entry: "tree3d.html",
    appId: "com.wdac4x.mochitree.heart",
    appName: "Mochi Heart Tree",
    productName: "Mochi Heart Tree",
    fileSlug: "heart"
  }
};

export function getAppVariant(name) {
  const variant = appVariants[name];
  if (!variant) {
    throw new Error(`Unknown app variant "${name}". Choose one of: ${Object.keys(appVariants).join(", ")}`);
  }
  return variant;
}
