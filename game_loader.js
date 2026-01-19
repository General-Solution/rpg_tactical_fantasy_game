/**
 * Game loader for RPG Tactical Fantasy Game using Pyodide.
 */

const PYODIDE_VERSION = '0.27.0';
const PYODIDE_CDN = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;

// Storage key prefix for localStorage - must match STORAGE_KEY_PREFIX in storage.py
const STORAGE_KEY_PREFIX = 'rpgtfg_';

class GameLoader {
    constructor() {
        this.loadingStatus = document.getElementById('loading-status');
        this.progressBar = document.getElementById('progress-bar');
        this.loadingDiv = document.getElementById('loading');
        this.gameContainer = document.getElementById('game-container');
        this.pyodide = null;
    }

    setProgress(percent, status) {
        this.progressBar.style.width = percent + '%';
        this.loadingStatus.textContent = status;
    }

    showError(message) {
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-message';
        errorDiv.innerHTML = `<strong>Error:</strong> ${message}`;
        this.loadingDiv.appendChild(errorDiv);
        console.error('Game Error:', message);
    }

    setupCanvas() {
        const canvas = document.getElementById('canvas');

        // Set initial size matching game dimensions
        canvas.width = 1056;
        canvas.height = 768;

        // Make canvas focusable for keyboard input
        canvas.tabIndex = 1;

        // Show the game container and canvas before pygame init
        this.gameContainer.style.display = 'flex';
        canvas.style.display = 'block';
    }

    async loadPyodideRuntime() {
        this.setProgress(5, 'Loading Pyodide runtime...');

        this.pyodide = await loadPyodide({
            indexURL: PYODIDE_CDN
        });

        // Set the canvas for SDL/pygame rendering
        const canvas = document.getElementById('canvas');
        this.pyodide.canvas.setCanvas2D(canvas);

        return this.pyodide;
    }

    async installPackages() {
        this.setProgress(15, 'Installing packages...');
        await this.pyodide.loadPackage(['micropip']);

        const micropip = this.pyodide.pyimport('micropip');

        this.setProgress(20, 'Installing pygame-ce...');
        await micropip.install('pygame-ce');

        this.setProgress(25, 'Installing lxml...');
        await micropip.install('lxml');

        this.setProgress(30, 'Installing pygame-popup...');
        await micropip.install('pygame-popup');

        this.setProgress(35, 'Installing pytmx...');
        await micropip.install('pytmx');
    }

    async downloadAssets() {
        this.setProgress(40, 'Downloading game assets...');

        const response = await fetch('assets.zip');
        if (!response.ok) {
            throw new Error(`Failed to fetch assets.zip: ${response.status}`);
        }

        const buffer = await response.arrayBuffer();
        const uint8Array = new Uint8Array(buffer);

        this.setProgress(50, 'Extracting game assets...');
        this.pyodide.FS.writeFile('/tmp/assets.zip', uint8Array);

        await this.pyodide.runPythonAsync(`
import zipfile
import os

with zipfile.ZipFile('/tmp/assets.zip', 'r') as zip_ref:
    zip_ref.extractall('/home/pyodide/game')

os.remove('/tmp/assets.zip')
        `);
    }

    setupLocalStorageBridge() {
        // Expose localStorage functions to Python via globalThis
        globalThis.gameStorage = {
            setItem: (key, value) => {
                try {
                    localStorage.setItem(STORAGE_KEY_PREFIX + key, value);
                    return true;
                } catch (e) {
                    console.error('localStorage setItem failed:', e);
                    return false;
                }
            },
            getItem: (key) => {
                try {
                    return localStorage.getItem(STORAGE_KEY_PREFIX + key);
                } catch (e) {
                    console.error('localStorage getItem failed:', e);
                    return null;
                }
            },
            removeItem: (key) => {
                try {
                    localStorage.removeItem(STORAGE_KEY_PREFIX + key);
                    return true;
                } catch (e) {
                    console.error('localStorage removeItem failed:', e);
                    return false;
                }
            },
            getAllKeys: () => {
                try {
                    const keys = [];
                    for (let i = 0; i < localStorage.length; i++) {
                        const key = localStorage.key(i);
                        if (key && key.startsWith(STORAGE_KEY_PREFIX)) {
                            keys.push(key.substring(STORAGE_KEY_PREFIX.length));
                        }
                    }
                    return keys;
                } catch (e) {
                    console.error('localStorage getAllKeys failed:', e);
                    return [];
                }
            }
        };
    }

    async setupPygameEnvironment() {
        this.setProgress(60, 'Setting up pygame environment...');

        // Setup localStorage bridge for Python
        this.setupLocalStorageBridge();

        await this.pyodide.runPythonAsync(`
import os
import sys

# Change to game directory first
os.chdir('/home/pyodide/game')

# Add game directory to Python path
if '/home/pyodide/game' not in sys.path:
    sys.path.insert(0, '/home/pyodide/game')
        `);
    }

    async startGame() {
        this.setProgress(80, 'Starting game...');

        // Hide loading screen
        this.loadingDiv.style.display = 'none';

        // Setup fullscreen button
        document.getElementById('fullscreen-btn').addEventListener('click', () => {
            const canvas = document.getElementById('canvas');
            if (canvas.requestFullscreen) {
                canvas.requestFullscreen();
            } else if (canvas.webkitRequestFullscreen) {
                canvas.webkitRequestFullscreen();
            }
        });

        // Focus canvas for keyboard input
        document.getElementById('canvas').focus();

        this.setProgress(100, 'Running...');

        // Import and run main_web from assets
        await this.pyodide.runPythonAsync(`
import asyncio
from main_web import main
await main()
        `);
    }

    async run() {
        try {
            this.setupCanvas();
            await this.loadPyodideRuntime();
            await this.installPackages();
            await this.downloadAssets();
            await this.setupPygameEnvironment();
            await this.startGame();
        } catch (error) {
            this.showError(error.message);
            throw error;
        }
    }
}

// Start the game when the page loads
document.addEventListener('DOMContentLoaded', () => {
    const loader = new GameLoader();
    loader.run();
});
