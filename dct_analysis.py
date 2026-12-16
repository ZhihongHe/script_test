import cv2
import numpy as np


class DCTFeatureExtractor:

    def __init__(self, dct):

        self.dct = np.abs(
            np.asarray(dct, dtype=np.float64)
        )

        self.H, self.W = self.dct.shape

        yy, xx = np.meshgrid(
            np.arange(self.H),
            np.arange(self.W),
            indexing="ij"
        )

        self.radius = np.sqrt(xx**2 + yy**2)

        self.energy = self.dct ** 2

    # ==================================================
    # 1. Spectral Entropy
    # ==================================================
    def spectral_entropy(self):

        p = self.energy.flatten()

        p = p / (p.sum() + 1e-12)

        entropy = -np.sum(
            p * np.log2(p + 1e-12)
        )

        entropy /= np.log2(len(p))

        return entropy

    # ==================================================
    # 2. Power Law Alpha
    # ==================================================
    def power_law_alpha(self):

        r = self.radius.astype(np.int32)

        max_r = r.max()

        radial_energy = []

        radial_freq = []

        for i in range(1, max_r):

            mask = (r == i)

            if np.any(mask):

                e = self.energy[mask].mean()

                if e > 0:

                    radial_energy.append(e)

                    radial_freq.append(i)

        radial_energy = np.array(radial_energy)
        radial_freq = np.array(radial_freq)

        x = np.log(radial_freq)
        y = np.log(radial_energy)

        slope, _ = np.polyfit(x, y, 1)

        alpha = -slope

        return alpha

    # ==================================================
    # 3. Effective Rank
    # ==================================================
    def effective_rank(self):

        s = np.linalg.svd(
            self.dct,
            compute_uv=False
        )

        rank_eff = (
            np.sum(s)**2
        ) / (
            np.sum(s**2) + 1e-12
        )

        rank_eff /= len(s)

        return rank_eff

    # ==================================================
    # 4. Anisotropy
    # ==================================================
    def anisotropy(self):

        yy, xx = np.meshgrid(
            np.arange(self.H),
            np.arange(self.W),
            indexing="ij"
        )

        theta = np.arctan2(
            yy,
            xx + 1e-12
        )

        w = self.energy

        cos2 = np.sum(
            w * np.cos(2 * theta)
        )

        sin2 = np.sum(
            w * np.sin(2 * theta)
        )

        total = np.sum(w)

        anisotropy = np.sqrt(
            cos2**2 + sin2**2
        ) / (total + 1e-12)

        return anisotropy

    # ==================================================
    # 5. Spectral Centroid
    # ==================================================
    def spectral_centroid(self):

        centroid = np.sum(
            self.radius * self.energy
        ) / (
            np.sum(self.energy) + 1e-12
        )

        centroid /= np.max(self.radius)

        return centroid

    # ==================================================
    # 6. Sparsity
    # ==================================================
    def sparsity(self, percentile=90):

        th = np.percentile(
            self.dct,
            percentile
        )

        ratio = np.mean(
            self.dct > th
        )

        return ratio

    # ==================================================
    # Summary
    # ==================================================
    def extract(self):

        return {
            "spectral_entropy":
                self.spectral_entropy(),

            "power_law_alpha":
                self.power_law_alpha(),

            "effective_rank":
                self.effective_rank(),

            "anisotropy":
                self.anisotropy(),

            "spectral_centroid":
                self.spectral_centroid(),

            "sparsity":
                self.sparsity()
        }

def semantic_features(features):

    e = features["spectral_entropy"]
    a = features["power_law_alpha"]
    r = features["effective_rank"]
    an = features["anisotropy"]
    c = features["spectral_centroid"]

    alpha_norm = np.clip(a / 4.0, 0, 1)

    flatness = (
        (1-e)
        +(1-c)
        +(1-r)
        +alpha_norm
    ) / 4

    edge_strength = (
        an *
        (1-c)
    )

    detail_strength = (
        e+r+c
    ) / 3

    texture_strength = (
        e*r*(1-an)
    )

    noise_strength = (
        e*c*r*(1-an)
    )

    ringing_strength = (
        an*c*(1-e)
    )

    return {

        "flatness":
            np.clip(flatness,0,1),

        "edge_strength":
            np.clip(edge_strength,0,1),

        "detail_strength":
            np.clip(detail_strength,0,1),

        "texture_strength":
            np.clip(texture_strength,0,1),

        "noise_strength":
            np.clip(noise_strength,0,1),

        "ringing_strength":
            np.clip(ringing_strength,0,1),
    }

# main()
dct = np.loadtxt(
    r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\feature_cluster\review_collect\dct_collected\SR_data_img1040_r59_c114\dct.csv",
    # r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\feature_cluster\review_collect\dct_collected\DIV2K_0447_r101_c252\dct.csv",
    delimiter=","
)

extractor = DCTFeatureExtractor(dct)

features = extractor.extract()
strength = semantic_features(features)

for k, v in strength.items():
    print(f"{k:20s}: {v:.4f}")