/**
 * N.E.O.N. Orb Animation
 * Renders a dynamic, state-aware reactive orb using HTML5 Canvas.
 */

const canvas = document.getElementById('neon-orb');
const ctx = canvas.getContext('2d');
const statusText = document.getElementById('status-text');

let state = 'idle'; // idle, thinking, listening, speaking
let rotation = 0;
let pulse = 0;
let particles = [];

class Particle {
    constructor() {
        this.reset();
    }

    reset() {
        this.x = canvas.width / 2;
        this.y = canvas.height / 2;
        this.angle = Math.random() * Math.PI * 2;
        this.velocity = Math.random() * 2 + 1;
        this.life = Math.random() * 0.5 + 0.5;
        this.opacity = this.life;
        this.size = Math.random() * 2 + 1;
    }

    update() {
        this.x += Math.cos(this.angle) * this.velocity;
        this.y += Math.sin(this.angle) * this.velocity;
        this.life -= 0.01;
        this.opacity = this.life;
        if (this.life <= 0) this.reset();
    }

    draw() {
        ctx.beginPath();
        ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(0, 200, 255, ${this.opacity})`;
        ctx.fill();
    }
}

// Initialize particles
for (let i = 0; i < 30; i++) particles.push(new Particle());

function setOrbState(newState) {
    if (state === newState) return;
    state = newState;
    statusText.textContent = state.toUpperCase();
    console.log(`Orb State -> ${state}`);
}

function animate() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const centerX = canvas.width / 2;
    const centerY = canvas.height / 2;
    const time = Date.now() * 0.002;

    rotation += 0.02;
    pulse = Math.sin(time) * 5;

    // Outer Ring (Rotating Dashes)
    ctx.save();
    ctx.translate(centerX, centerY);
    ctx.rotate(rotation);
    ctx.beginPath();
    ctx.setLineDash([10, 20]);
    ctx.arc(0, 0, 50, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(0, 200, 255, 0.4)';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();

    // Inner Glow
    const gradient = ctx.createRadialGradient(centerX, centerY, 5, centerX, centerY, 40 + pulse);
    if (state === 'thinking') {
        gradient.addColorStop(0, 'rgba(123, 47, 255, 0.8)');
        gradient.addColorStop(1, 'rgba(123, 47, 255, 0)');
    } else if (state === 'listening') {
        gradient.addColorStop(0, 'rgba(255, 48, 96, 0.8)');
        gradient.addColorStop(1, 'rgba(255, 48, 96, 0)');
    } else {
        gradient.addColorStop(0, 'rgba(0, 200, 255, 0.6)');
        gradient.addColorStop(1, 'rgba(0, 200, 255, 0)');
    }

    ctx.beginPath();
    ctx.arc(centerX, centerY, 40 + pulse, 0, Math.PI * 2);
    ctx.fillStyle = gradient;
    ctx.fill();

    // Central Core
    ctx.beginPath();
    ctx.arc(centerX, centerY, 15 + (pulse * 0.5), 0, Math.PI * 2);
    ctx.fillStyle = state === 'thinking' ? '#7b2fff' : '#00c8ff';
    ctx.shadowBlur = 15;
    ctx.shadowColor = state === 'thinking' ? '#7b2fff' : '#00c8ff';
    ctx.fill();
    ctx.shadowBlur = 0;

    // Particle emissions for active states
    if (state === 'thinking' || state === 'speaking') {
        particles.forEach(p => {
            p.update();
            p.draw();
        });
    }

    requestAnimationFrame(animate);
}

animate();
window.setOrbState = setOrbState;
