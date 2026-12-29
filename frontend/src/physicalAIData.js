/**
 * Content for the Physical AI page (components/PhysicalAIView.jsx).
 * Add an entry to a list and the page picks it up. MODELS sorts itself,
 * newest first; new domains in PROJECTS appear in the filter by themselves.
 * Update TRACKER_CHECKED whenever MODELS is reviewed.
 */

const NV = "https://docs.nvidia.com/learning/physical-ai";
const SIM = `${NV}/getting-started-with-isaac-sim/latest`;
const LAB = `${NV}/getting-started-with-isaac-lab/latest`;

export const COURSES = [
  {
    title: "Getting Started With Isaac Sim",
    role: "Build and test the robot in simulation",
    text: "Follow one small robot, the Microduck, from an imported model to a simulated walker that is tested against real robot software.",
    href: `${SIM}/index.html`,
    modules: [
      ["Robot simulation fundamentals", `${SIM}/robot-simulation-fundamentals/index.html`],
      ["Building and importing robots", `${SIM}/building-and-importing-robots-in-isaac-sim/index.html`],
      ["Authoring simulation-ready assets", `${SIM}/authoring-simulation-ready-assets-in-isaac-sim/index.html`],
      ["Software-in-the-loop testing with ROS 2", `${SIM}/software-in-the-loop-testing-in-isaac-sim/index.html`],
      ["Synthetic data for perception", `${SIM}/generating-synthetic-data-for-perception-in-isaac-sim/index.html`],
    ],
  },
  {
    title: "Getting Started With Isaac Lab",
    role: "Teach the robot a skill",
    text: "Train an SO-101 robot arm to place a vial in a rack: a teacher policy learns in simulation, then a student policy learns the task from camera and joint data.",
    href: `${LAB}/index.html`,
    modules: [
      ["Robot learning fundamentals", `${LAB}/robot-learning-fundamentals/index.html`],
      ["Isaac Lab basics", `${LAB}/isaac-lab-basics/index.html`],
      ["Train a robot arm", `${LAB}/train-a-robot-arm/index.html`],
      ["Transfer policies from simulation to reality", `${LAB}/transfer-policies-from-simulation-to-reality/index.html`],
    ],
  },
];

export const PROJECTS = [
  { domain: "Laboratory science", name: "PyLabRobot", by: "MIT and collaborators", type: "Software",
    text: "One Python interface for liquid-handling robots from different makers, including Hamilton, Tecan and Opentrons.",
    href: "https://pmc.ncbi.nlm.nih.gov/articles/PMC10369895" },
  { domain: "Laboratory science", name: "PRISM", by: "Research preprint, 2026", type: "Research",
    text: "Language-model agents write an experimental protocol, check it in simulation and run it on off-the-shelf lab robots.",
    href: "https://arxiv.org/abs/2601.05356" },
  { domain: "Laboratory science", name: "Low-cost self-driving liquid handling lab", by: "Digital Discovery, 2026", type: "Tutorial",
    text: "A guide to the code and hardware behind a small lab that chooses and runs its own next experiment.",
    href: "https://pubs.rsc.org/en/content/articlepdf/2026/dd/d5dd00525f" },

  { domain: "Healthcare and surgery", name: "Isaac for Healthcare", by: "NVIDIA", type: "Framework",
    text: "Simulation, sensor models and reference workflows for robotic surgery, robotic ultrasound and telesurgery.",
    href: "https://github.com/isaac-for-healthcare" },
  { domain: "Healthcare and surgery", name: "Medical Physics Simulation", by: "NVIDIA", type: "Simulation",
    text: "Open source, GPU-accelerated modelling of how medical devices interact with anatomy, for training robots on rare cases.",
    href: "https://blogs.nvidia.com/blog/medical-physics-simulation-open-source/" },
  { domain: "Healthcare and surgery", name: "Hospital delivery robot fleet", by: "University of Tartu", type: "Field test",
    text: "Mobile robots carried time-critical samples from intensive care to the laboratory at Tartu University Hospital. Source code is published.",
    href: "https://www.frontiersin.org/articles/10.3389/frobt.2022.922835/full" },

  { domain: "Care and assistive living", name: "Stretch 4", by: "Hello Robot", type: "Robot",
    text: "A wheeled mobile manipulator with open-source code, piloted with people who have severe mobility impairments.",
    href: "https://www.hello-robot.com" },

  { domain: "Agriculture", name: "FarmBot", by: "FarmBot", type: "Robot",
    text: "An open-source gantry robot for small-scale precision growing, with open hardware designs and software.",
    href: "https://www.farm.bot/pages/open-source" },
  { domain: "Agriculture", name: "AgriCruiser", by: "UCLA", type: "Robot",
    text: "A low-cost robot that drives over crop rows and adapts to different crops and row layouts.",
    href: "https://arxiv.org/abs/2509.25056" },

  { domain: "Logistics and facilities", name: "Open-RMF", by: "Open Robotics", type: "Software",
    text: "Coordinates robot fleets from different makers and connects them to lifts and doors. First developed for hospitals.",
    href: "https://www.openrobotics.org/blog/2021/10/21/common-language-interop" },
  { domain: "Logistics and facilities", name: "OpenAMRobot", by: "OpenAMRobot", type: "Robot",
    text: "A modular dual-arm mobile robot for manufacturing, warehouse work and last-mile logistics.",
    href: "https://github.com/openAMRobot" },

];

export const STEPS = [
  ["Collect", "Record human demonstrations, or build the task in simulation."],
  ["Train", "Learn a policy by imitation, by reinforcement learning, or both."],
  ["Test", "Measure the policy in simulation before it touches hardware."],
  ["Deploy", "Run it on the real robot, then collect more data and repeat."],
];

export const LEARNING = [
  { domain: "Many robot types", name: "Isaac Lab", by: "NVIDIA", type: "Reinforcement and imitation learning",
    text: "Open-source training framework with ready-made tasks for arms, hands, four-legged robots and humanoids.",
    href: "https://developer.nvidia.com/isaac/lab" },
  { domain: "Many robot types", name: "LeRobot", by: "Hugging Face", type: "Imitation and reinforcement learning",
    text: "Teleoperate, record, train and deploy with one library. Supports low-cost arms such as the SO-101, the LeKiwi mobile robot, Reachy 2 and the Unitree G1.",
    href: "https://huggingface.co/docs/lerobot/en" },
  { domain: "Many robot types", name: "MuJoCo Playground", by: "MuJoCo contributors", type: "Reinforcement learning",
    text: "Open-source robot environments for training in simulation and moving to hardware.",
    href: "https://playground.mujoco.org/" },

  { domain: "Many robot types", name: "Newton", by: "NVIDIA, Google DeepMind and Disney Research", type: "Physics engine",
    text: "Open-source, GPU-accelerated physics for robot training. Works with Isaac Lab and MuJoCo Playground.",
    href: "https://developer.nvidia.com/newton-physics" },

  { domain: "Robot arms", name: "robomimic", by: "ARISE Initiative", type: "Imitation learning",
    text: "Datasets and algorithms for teaching manipulation tasks from recorded demonstrations.",
    href: "https://github.com/ARISE-Initiative/robomimic" },
  { domain: "Robot arms", name: "Mobile ALOHA", by: "Stanford University", type: "Imitation learning",
    text: "A low-cost two-armed robot on wheels that learned household tasks, such as cooking shrimp, from human demonstrations.",
    href: "https://mobile-aloha.github.io" },

  { domain: "Humanoids and legged robots", name: "Isaac GR00T", by: "NVIDIA", type: "Foundation model",
    text: "Open models and workflows for humanoid robots. GR00T N1.7 can be downloaded today. Its successor, GR00T 2, is in the model tracker.",
    href: "https://www.nvidia.com/en-us/industries/robotics/isaac-groot/" },
  { domain: "Humanoids and legged robots", name: "Unitree RL Mjlab", by: "Unitree", type: "Reinforcement learning",
    text: "Trains walking and motion imitation for Unitree robots, including the four-legged Go2 and the G1 humanoid.",
    href: "https://github.com/unitreerobotics/unitree_rl_mjlab" },
  { domain: "Humanoids and legged robots", name: "RSL-RL", by: "ETH Zurich and NVIDIA", type: "Reinforcement learning",
    text: "A compact GPU learning library that works with Isaac Lab, Legged Gym and MuJoCo Playground.",
    href: "https://github.com/leggedrobotics/rsl_rl" },

  { domain: "Mobile robots", name: "COMPASS", by: "NVIDIA", type: "Imitation and reinforcement learning",
    text: "Starts with navigation skills from one robot and adapts them into a single policy for robots with different bodies.",
    href: "https://github.com/NVlabs/COMPASS" },
  { domain: "Drones", name: "gym-pybullet-drones", by: "Learning Systems Lab", type: "Reinforcement learning",
    text: "Simulated quadcopters for learning flight control, with one drone or several.",
    href: "https://github.com/learnsyslab/gym-pybullet-drones" },

  { domain: "Shared models and data", name: "openpi", by: "Physical Intelligence", type: "Foundation model",
    text: "Open vision-language-action models, including π₀ and π₀.₅, that can be fine-tuned for other robots.",
    href: "https://github.com/Physical-Intelligence/openpi" },
  { domain: "Shared models and data", name: "Open X-Embodiment", by: "21 institutions", type: "Dataset",
    text: "More than one million robot trajectories recorded on 22 types of robot, with pre-trained models.",
    href: "https://robotics-transformer-x.github.io" },
];

export const TRACKER_CHECKED = "29 December 2026";

export const APPROACHES = [
  ["Reinforcement learning", "The robot learns by trial and error, guided by rewards. Deep reinforcement learning does this with neural networks."],
  ["Vision-language-action", "One model sees the scene, reads an instruction and outputs the robot's movements."],
  ["World models", "The model learns to predict what happens next, so a robot or agent can practise or plan in imagined scenes."],
  ["World action models", "The model predicts the future scene and the robot's actions together."],
];

// date: YYYY-MM-DD (use the 1st if only the month is known, and set month: true)
export const MODELS = [
  { date: "2026-12-16", kind: "Vision-language-action", name: "π₁", by: "Physical Intelligence", access: "Partner API, waitlist",
    text: "Treats robot actions as a core type of training data, and aims at longer tasks and unfamiliar robots.",
    href: "https://www.pi.website/blog/pi1" },
  { date: "2026-11-10", kind: "Vision-language-action", name: "Gemini Robotics 2.5", by: "Google DeepMind", access: "Partners only",
    text: "Improves dexterity and reliability. Piloted with Apptronik's Apollo humanoid at Mercedes-Benz.",
    href: "https://deepmind.google/blog/gemini-robotics-2-5-accelerates-real-world-physical-intelligence/" },
  { date: "2026-11-09", kind: "World action models", name: "GR00T 2", by: "NVIDIA", access: "Early access announced",
    text: "Predicts future video and robot actions together. Built on Cosmos and trained largely on video of people at work.",
    href: "https://blogs.nvidia.com/blog/robotics-simulation-advancements-corl/" },
  { date: "2026-07-30", kind: "Vision-language-action", name: "Gemini Robotics 2 and ER 2", by: "Google DeepMind", access: "ER 2 in the Gemini API",
    text: "Adds whole-body control, five-finger hands and teamwork between robots. ER 2 is the reasoning model.",
    href: "https://www.marktechpost.com/2026/07/30/google-deepmind-gemini-robotics-2-whole-body-control-dexterity-multi-robot-collaboration/" },
  { date: "2026-06-01", kind: "World models", name: "Cosmos 3", by: "NVIDIA", access: "Open weights and code",
    text: "One family of models for language, images, video, audio and robot actions.",
    href: "https://arxiv.org/abs/2606.02800" },
  { date: "2026-04-16", kind: "Vision-language-action", name: "π₀.₇", by: "Physical Intelligence", access: "Research post",
    text: "A steerable general-purpose robot model that generalises better to new situations.",
    href: "https://www.pi.website/blog/pi07" },
  { date: "2026-03-19", kind: "Reinforcement learning", name: "RL Token", by: "Physical Intelligence", access: "Research post",
    text: "Fine-tunes a robot model for precise tasks on the real robot, using a few hours of data.",
    href: "https://www.pi.website/research/rlt" },
  { date: "2026-02-19", kind: "World action models", name: "DreamZero", by: "NVIDIA", access: "Open weights and code",
    text: "A 14-billion-parameter model that adapts to a new robot from a small amount of play data. GR00T 2 builds on this research.",
    href: "https://arxiv.org/abs/2602.15922" },
  { date: "2025-11-17", kind: "Reinforcement learning", name: "π*₀.₆", by: "Physical Intelligence", access: "Paper",
    text: "A general-purpose robot model that improves from its own attempts and from human corrections.",
    href: "https://www.pi.website/blog/pistar06" },
  { date: "2025-08-05", kind: "World models", name: "Genie 3", by: "Google DeepMind", access: "Research post",
    text: "Creates explorable worlds from a text prompt, and was tested as a training ground for AI agents.",
    href: "https://deepmind.google/blog/genie-3-a-new-frontier-for-world-models/" },
  { date: "2025-06-01", month: true, kind: "World models", name: "V-JEPA 2", by: "Meta", access: "Paper",
    text: "Learns from video, then plans reaching, grasping and placing on a robot arm without task-specific training.",
    href: "https://arxiv.org/abs/2506.09985" },
  { date: "2025-06-02", kind: "Vision-language-action", name: "SmolVLA", by: "Hugging Face", access: "Open weights and code",
    text: "A compact model designed for affordable robots, released with its training data.",
    href: "https://arxiv.org/abs/2506.01844" },
  { date: "2025-04-02", kind: "World models", name: "DreamerV3", by: "Google DeepMind and University of Toronto", access: "Paper and code",
    text: "Reinforcement learning inside a learned world model. One set-up handled more than 150 tasks. Published in Nature.",
    href: "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12003158/" },
  { date: "2024-10-29", kind: "Reinforcement learning", name: "HIL-SERL", by: "UC Berkeley", access: "Paper and code",
    text: "Teaches precise manipulation on a real robot in 1 to 2.5 hours, with a person correcting mistakes.",
    href: "https://arxiv.org/abs/2410.21845" },
  { date: "2024-06-13", kind: "Vision-language-action", name: "OpenVLA", by: "Stanford-led team", access: "Open weights and code",
    text: "A 7-billion-parameter open model that helped other teams build and fine-tune their own.",
    href: "https://arxiv.org/abs/2406.09246" },
  { date: "2023-04-26", kind: "Reinforcement learning", name: "Humanoid robot soccer", by: "Google DeepMind", access: "Paper",
    text: "Deep reinforcement learning taught small humanoids to play one-against-one, moving straight from simulation to real robots.",
    href: "https://arxiv.org/abs/2304.13653" },
].sort((a, b) => b.date.localeCompare(a.date));

export const KIDS = [
  { domain: "Learning to code and build", name: "LEGO Education Computer Science & AI", by: "LEGO Education", type: "Primary and lower secondary",
    text: "Classroom kits for groups of four, with lessons on coding and how AI works. Replaces the retired SPIKE sets.",
    href: "https://www.lego.com/en-gb/aboutus/news/2026/january/lego-education-cs-ai" },
  { domain: "Learning to code and build", name: "Thymio", by: "EPFL and Mobsya", type: "Open source",
    text: "A small classroom robot with open hardware and software, made by a non-profit association.",
    href: "https://www.epfl.ch/labs/mobots/robots-technologies/thymio" },
  { domain: "Learning to code and build", name: "mBot2", by: "Makeblock", type: "Age 6+",
    text: "A build-it-yourself wheeled robot. Children start with coding blocks and move on to Python.",
    href: "https://www.makeblock.com/pages/mbot2-coding-robot" },
  { domain: "Learning to code and build", name: "VEX Robotics", by: "VEX", type: "Pre-school to university",
    text: "A family of kits that grows with the learner, from VEX 123 for the youngest to VEX V5.",
    href: "https://www.vexrobotics.com/" },

  { domain: "Play and entertainment", name: "Sphero BOLT+", by: "Sphero", type: "Age 8+",
    text: "A programmable robot ball for games and challenges, from simple blocks to advanced coding.",
    href: "https://sphero.com/products/sphero-bolt-plus/" },
  { domain: "Play and entertainment", name: "Reachy Mini", by: "Pollen Robotics and Hugging Face", type: "Open source, build with an adult",
    text: "An expressive desktop robot kit that sees, hears and moves, with apps that families can change and share.",
    href: "https://github.com/pollen-robotics/reachy_mini" },
  { domain: "Play and entertainment", name: "Bipedal robotic character", by: "Disney Research", type: "Research",
    text: "How reinforcement learning turns an animator's ideas into a walking robot with personality.",
    href: "https://la.disneyresearch.com/publication/design-and-control-of-a-bipedal-robotic-character/" },
  { domain: "Play and entertainment", name: "Olaf, brought to life", by: "Disney Research", type: "Research",
    text: "A film character built as a real robot, with movement learned from animation.",
    href: "https://arxiv.org/abs/2512.16705" },
];
