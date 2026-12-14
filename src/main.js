import './styles/main.css';
import { SoundManager } from './audio/soundManager.js';
import { UIManager } from './ui/UIManager.js';
import { GameEngine } from './game/GameEngine.js';

const canvas = document.getElementById('game-canvas');
const sound = new SoundManager();
const ui = new UIManager(sound);
const engine = new GameEngine(canvas, ui, sound);
ui.attachEngine(engine);

// Expose subtle debug hook for local testing if needed
window.__capyGame = engine;
