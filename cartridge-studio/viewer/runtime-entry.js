import {
    ACESFilmicToneMapping, Box3, CanvasTexture, DirectionalLight, HemisphereLight,
    PerspectiveCamera, PMREMGenerator, Scene, SRGBColorSpace, Vector3, WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

window.Cartridge3D = {
    ACESFilmicToneMapping, Box3, CanvasTexture, DirectionalLight, HemisphereLight,
    PerspectiveCamera, PMREMGenerator, Scene, SRGBColorSpace, Vector3, WebGLRenderer,
    OrbitControls, GLTFLoader, RoomEnvironment,
};
