export interface VisualizerContext {
  gameId: string
  gameType: string
  playerId: string | null
  mode: 'player' | 'viewer'
  getState: () => { state: any; version: number }
  sendGameEvent: (eventType: string, data: any) => Promise<void>
  getBlob: (filename: string) => Promise<string | null>
  getVID: () => number
}

export interface VisualizerObject {
  initialize(container: HTMLElement, context: VisualizerContext): void
  cleanup(): void
  onStateUpdate(isFull: boolean, state: any, version: number): void
  onGameEvent(eventType: string, data: any): void
}
