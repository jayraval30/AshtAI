/**
 * Active birth profile and chart snapshot selection store.
 */
// TODO: Support switching between multiple profiles and saving selected chart snapshot

interface ProfileState {
  activeProfileId: string | null;
  activeSnapshotId: string | null;
}

export const profileStore: ProfileState = {
  activeProfileId: null,
  activeSnapshotId: null,
};
