import { create } from 'zustand';
import type { Migration, AgentEvent } from '../types';

interface MigrationStore {
  activeMigrationId: string | null;
  migrations: Migration[];
  liveEvents: AgentEvent[];
  setActiveMigration: (id: string | null) => void;
  setMigrations: (migrations: Migration[]) => void;
  appendEvent: (event: AgentEvent) => void;
  clearEvents: () => void;
}

export const useMigrationStore = create<MigrationStore>((set) => ({
  activeMigrationId: null,
  migrations: [],
  liveEvents: [],
  setActiveMigration: (id) => set({ activeMigrationId: id }),
  setMigrations: (migrations) => set({ migrations }),
  appendEvent: (event) => set((s) => ({ liveEvents: [...s.liveEvents, event] })),
  clearEvents: () => set({ liveEvents: [] }),
}));
