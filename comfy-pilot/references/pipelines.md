# Pipelines prouvés

## Table des matières
1. [LTX 2.3 IC-LoRA Motion Track Control](#ltx-23-ic-lora-motion-track-control)
2. [LTX 2.3 Image-to-Video (two-pass)](#ltx-23-image-to-video-two-pass)
3. [Z-Image Turbo (Text-to-Image)](#z-image-turbo-text-to-image)

---

## LTX 2.3 IC-LoRA Motion Track Control

Pipeline vidéo avec contrôle de mouvement par trajectoires dessinées. Installé et testé sur VPS SimplePod.

### Modèles requis (tous installés)

| Modèle | Fichier | Dossier | Taille |
|--------|---------|---------|--------|
| Checkpoint LTX 2.3 | `ltx-2.3-22b-dev.safetensors` | `models/checkpoints/` | 43 GB |
| Text Encoder Gemma 3 | `comfy_gemma_3_12B_it.safetensors` | `models/text_encoders/` | 23 GB |
| Distilled LoRA | `ltx-2.3-22b-distilled-lora-384.safetensors` | `models/loras/ltxv/ltx2/` | 7.1 GB |
| IC-LoRA Motion Track | `ltx-2.3-22b-ic-lora-motion-track-control-ref0.5.safetensors` | `models/loras/ltxv/ltx2/` | 313 MB |

**Note text encoder** : Le fichier sur HF s'appelle `gemma_3_12B_it.safetensors` mais le workflow attend `comfy_gemma_3_12B_it.safetensors` → renommé au download.

### Nodes spécifiques du workflow

| Node | Rôle |
|------|------|
| `LTXICLoRALoaderModelOnly` | Charge IC-LoRA + extrait downscale factor |
| `LTXAddVideoICLoRAGuide` | Ajoute la vidéo référence comme guide |
| `LTXVDrawTracks` + `LTXVSparseTrackEditor` | Dessiner trajectoires de mouvement |
| `LTXVAudioVAEDecode` + `LTXVEmptyLatentAudio` | Audio natif LTX 2.3 |
| `GemmaAPITextEncode` | Text encoder Gemma 3 |
| `LTXAVTextEncoderLoader` | Charge text encoder + checkpoint |
| `VAEDecodeTiled` | Décodage tuilé (tile=512, overlap=64) |
| `CFGGuider` | Guidance CFG |
| `ManualSigmas` | Sigmas manuels |
| `SamplerCustomAdvanced` | Sampler avancé |
| `LTXVConditioning` | Conditioning LTX |
| `LTXVImgToVideoConditionOnly` | I2V conditioning |
| `LTXVPreprocess` | Preprocessing image |
| `LTXVConcatAVLatent` / `LTXVSeparateAVLatent` | Concat/sépare audio+video latent |
| `LTXVCropGuides` | Crop guides pour upscale |

### Custom nodes requis

| Custom Node | Repo | Pourquoi |
|-------------|------|----------|
| `ComfyUI-LTXVideo` | Lightricks | Nodes LTX obligatoires |
| `ComfyUI-VideoHelperSuite` | Kosinkadink | Sauvegarde vidéos |
| `ComfyMath` | evanspearman | `CM_FloatToInt` et conversions math |
| `ComfyUI_essentials` | cubiq | `SimpleMath+` (attention PAS dans ComfyMath !) |

### Workflow JSON

Fichier : `user/default/workflows/LTX-2.3_IC-LoRA_Motion_Track.json` sur le VPS.

Source originale : [Ai Verse YouTube](https://www.youtube.com/watch?v=bkdRj5afSKk), workflow téléchargé depuis Google Drive.

### Pièges connus

- **`SimpleMath+` ≠ ComfyMath** : C'est dans `ComfyUI_essentials` (cubiq), pas dans ComfyMath
- **`libgl1-mesa-glx`** : Nécessaire pour VideoHelperSuite sur Ubuntu headless
- **LoRA subdirectory** : Les LoRAs LTX 2.3 sont dans `models/loras/ltxv/ltx2/` (sous-dossier)
- **Restart après install nodes** : Toujours kill -9 l'ancien process et relancer

### Références HuggingFace

| Repo | Contenu |
|------|---------|
| `Lightricks/LTX-2.3` | Base model, distilled LoRA, upscaler |
| `Lightricks/LTX-2.3-22b-IC-LoRA-Motion-Track-Control` | IC-LoRA Motion Track |
| `Comfy-Org/ltx-2` | Text encoders ComfyUI (split_files/) |

---

## LTX 2.3 Image-to-Video (two-pass)

Pipeline two-pass : low-res → latent 2x upscale → high-res. ~3-5 min sur RTX 5090 pour 121 frames à 25fps (1280x720).

### Chaîne de nodes (format API)

```
Models:        CheckpointLoaderSimple → LoraLoaderModelOnly (distilled, strength 0.5)
               LTXAVTextEncoderLoader → CLIPTextEncode (pos) + CLIPTextEncode (neg)
               LTXVAudioVAELoader
               LatentUpscaleModelLoader

Image prep:    [input IMAGE] → ResizeImageMaskNode (1280x720)
               → ResizeImagesByLongerEdge (1536)
               → LTXVPreprocess (img_compression=18)

Conditioning:  CLIPTextEncode (pos) + CLIPTextEncode (neg)
               → LTXVConditioning (frame_rate=25)

Low-res pass:  EmptyLTXVLatentVideo (640x360, 121 frames)
               LTXVEmptyLatentAudio (121 frames, 25fps)
               LTXVImgToVideoInplace (strength=0.7, bypass=False)
               LTXVConcatAVLatent
               CFGGuider (cfg=1) + KSamplerSelect (euler_ancestral_cfg_pp)
               ManualSigmas ("1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0")
               SamplerCustomAdvanced → LTXVSeparateAVLatent

Upscale:       LTXVLatentUpsampler (2x)

High-res pass: LTXVImgToVideoInplace (strength=1.0, bypass=False)
               LTXVCropGuides
               LTXVConcatAVLatent
               CFGGuider (cfg=1) + KSamplerSelect (euler_cfg_pp)
               ManualSigmas ("0.85, 0.7250, 0.4219, 0.0")
               SamplerCustomAdvanced → LTXVSeparateAVLatent

Decode:        VAEDecodeTiled (tile=768, overlap=64, temporal=4096, temporal_overlap=4)
               LTXVAudioVAEDecode

Output:        CreateVideo (fps=25) → SaveVideo
```

### Noms de paramètres API (validés)

Ces noms divergent des templates — toujours utiliser ceux-ci :

| Node | Paramètre correct | Nom template (FAUX) |
|------|--------------------|---------------------|
| `ResizeImageMaskNode` | `resize_type.crop` | `crop` |
| `ResizeImageMaskNode` | `scale_method` | `interpolation` |
| `LTXVPreprocess` | `img_compression` | `num_latent_frames` |
| `LTXVImgToVideoInplace` | `strength` | `image_denoise_strength` |

### Modèles requis

| Modèle | Fichier |
|--------|---------|
| Checkpoint | `ltx-2.3-22b-dev-fp8.safetensors` |
| Distilled LoRA | `ltx-2.3-22b-distilled-lora-384.safetensors` (strength 0.5) |
| Text encoder | `gemma_3_12B_it_fp4_mixed.safetensors` |
| Latent upscaler | `ltx-2.3-spatial-upscaler-x2-1.0.safetensors` |

---

## Z-Image Turbo (Text-to-Image)

Pipeline t2i ultra-rapide. ~2s/image sur RTX 5090.

### Workflow API format complet

```python
wf = {
    "1": {"class_type": "UNETLoader", "inputs": {
        "unet_name": "z_image_turbo_bf16.safetensors",
        "weight_dtype": "default"
    }},
    "2": {"class_type": "CLIPLoader", "inputs": {
        "clip_name": "qwen_3_4b.safetensors",
        "type": "lumina2",
        "device": "default"
    }},
    "3": {"class_type": "VAELoader", "inputs": {
        "vae_name": "ae.safetensors"
    }},
    "4": {"class_type": "ModelSamplingAuraFlow", "inputs": {
        "shift": 3,
        "model": ["1", 0]
    }},
    "5": {"class_type": "LoraLoader", "inputs": {
        "lora_name": "z_image_turbo/zit-c64.safetensors",
        "strength_model": 1.0,
        "strength_clip": 1.0,
        "model": ["4", 0],
        "clip": ["2", 0]
    }},
    "6": {"class_type": "CLIPTextEncode", "inputs": {
        "text": "PROMPT_HERE",
        "clip": ["5", 1]
    }},
    "7": {"class_type": "ConditioningZeroOut", "inputs": {
        "conditioning": ["6", 0]
    }},
    "8": {"class_type": "EmptySD3LatentImage", "inputs": {
        "width": 1024,
        "height": 1024,
        "batch_size": 1
    }},
    "9": {"class_type": "KSampler", "inputs": {
        "seed": 42,
        "control_after_generate": "fixed",
        "steps": 8,
        "cfg": 1,
        "sampler_name": "res_multistep",
        "scheduler": "simple",
        "denoise": 1,
        "model": ["5", 0],
        "positive": ["6", 0],
        "negative": ["7", 0],
        "latent_image": ["8", 0]
    }},
    "10": {"class_type": "VAEDecode", "inputs": {
        "samples": ["9", 0],
        "vae": ["3", 0]
    }},
    "11": {"class_type": "SaveImage", "inputs": {
        "filename_prefix": "YYYYMMDD_slug",
        "images": ["10", 0]
    }}
}
```

### Skip LoRA (baseline)

Si pas besoin de LoRA, retirer node "5" et rewirer :
- `CLIPLoader` (2) directement vers `CLIPTextEncode` (6) : `clip: ["2", 0]`
- `ModelSamplingAuraFlow` (4) directement vers `KSampler` (9) : `model: ["4", 0]`

### Modèles requis

| Modèle | Fichier | Type |
|--------|---------|------|
| UNET | `z_image_turbo_bf16.safetensors` | diffusion_models |
| CLIP | `qwen_3_4b.safetensors` | text_encoders |
| VAE | `ae.safetensors` | vae |
| LoRA (optionnel) | `z_image_turbo/zit-c64.safetensors` | loras |

### LoRA subfolder conventions

- Z-Image Turbo : `z_image_turbo/name.safetensors`
- Z-Image Base : `z_image/name.safetensors`
- LTX : `ltxv/ltx2/name.safetensors`
