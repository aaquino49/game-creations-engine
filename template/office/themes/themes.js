import { newOffices } from './habitats.js';
import { drawCartoonOffice, drawCartoonDesk, drawCartoonPerson, drawCartoonFront } from './cartoon.js';
import { drawOffice as drawRobotsOffice, drawDesk as drawRobotsDesk, drawPerson as drawRobotsPerson, drawFront as drawRobotsFront } from './robots.js';
import { drawOffice as drawFoodOffice, drawDesk as drawFoodDesk, drawPerson as drawFoodPerson, drawFront as drawFoodFront } from './food.js';

export const OFFICE_THEMES = {
  cartoon: {
    id: 'cartoon',
    label: 'Cartoon office',
    kicker: 'CARTOON OFFICE VIEW',
    title: 'The cartoon office',
    toggleText: 'Off · Cartoon office — switch on for siege',
    ariaName: 'Cartoon development office',
    drawOffice(s) { drawCartoonOffice(s); },
    drawDesk(s, x, y, agent, color) { drawCartoonDesk(s, x, y, agent, color); },
    drawPerson(s, x, y, agent, i, behavior, color) { drawCartoonPerson(s, x, y, agent, i, behavior, color); },
    drawFront(s) { drawCartoonFront(s); },
    background: '#d5e6d8',
    tagline: 'A LITTLE OFFICE. BIG IDEAS.',
  },
  robots: {
    id: 'robots',
    label: 'Robot office',
    kicker: 'ROBOT OFFICE VIEW',
    title: 'The robot office',
    toggleText: 'Off · Robot office — switch on for siege',
    ariaName: 'Robot development office',
    drawOffice(s) { drawRobotsOffice(s); },
    drawDesk(s, x, y, agent, color) { drawRobotsDesk(s, x, y, agent, color); },
    drawPerson(s, x, y, agent, i, behavior, color) { drawRobotsPerson(s, x, y, agent, i, behavior, color); },
    drawFront(s) { drawRobotsFront(s); },
    background: '#2f3a44',
    tagline: 'BEEP BOOP. SHIP IT.',
  },
  food: {
    id: 'food',
    label: 'Food office',
    kicker: 'FOOD OFFICE VIEW',
    title: 'The food office',
    toggleText: 'Off · Food office — switch on for siege',
    ariaName: 'Food development office',
    drawOffice(s) { drawFoodOffice(s); },
    drawDesk(s, x, y, agent, color) { drawFoodDesk(s, x, y, agent, color); },
    drawPerson(s, x, y, agent, i, behavior, color) { drawFoodPerson(s, x, y, agent, i, behavior, color); },
    drawFront(s) { drawFoodFront(s); },
    background: '#f7e8d5',
    tagline: 'FRESHLY BAKED BUILDS.',
  },
  ...newOffices,
};

export function themeIds() {
  return Object.keys(OFFICE_THEMES);
}
