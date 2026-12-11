// Copy shown on the site. Facts come only from assets/floor-plan.png (no prices or areas invented).
export const FLOORS = {
  1: {
    title: "Lower floor",
    desc: "Living and dining open onto the garden patio; dry and wet kitchens, two bedrooms, a maid's room and a private courtyard open to the sky.",
    caption: "Level 1, living & dining",
    text: "The living room opens onto the patio and garden; the dining room, dry kitchen and courtyard follow along one long, light-filled axis.",
  },
  2: {
    title: "Upper floor",
    desc: "A family hall overlooking the courtyard, the master suite with walk-in wardrobe and bath, three more bedrooms and a balcony.",
    caption: "Level 2, master suite",
    text: "The master bedroom looks out through timber screens to the lagoon; the walk-in wardrobe and bath lead off it, the family hall beyond.",
  },
};

// 360° rooms; ids match media/pano/<id>.jpg
export const ROOMS = {
  living: { label: "Living", floor: 1 },
  dining: { label: "Dining & dry kitchen", floor: 1 },
  bedroom_g: { label: "Garden bedroom", floor: 1 },
  courtyard: { label: "Courtyard", floor: 1 },
  patio: { label: "Patio & garden", floor: 1 },
  hall: { label: "Family hall", floor: 2 },
  master: { label: "Master bedroom", floor: 2 },
  master_bath: { label: "Master bath", floor: 2 },
  bedroom_2: { label: "Bedroom 2", floor: 2 },
  bedroom_4: { label: "Bedroom 4", floor: 2 },
};
