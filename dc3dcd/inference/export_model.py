import argparse
import json
from pathlib import Path

import numpy as np
from torch import nn

from dc3dcd.inference.docker_model import SonarLabeler


class ModelExport:
    def __init__(self):
        self.weights = {}

    def layers(self, module, key):
        if module is None or isinstance(module, (nn.Identity, nn.Dropout)):
            return []
        if hasattr(module, "batch_norm"):
            return self.layers(module.batch_norm, key)
        if isinstance(module, nn.Sequential):
            return [layer for index, child in enumerate(module) for layer in self.layers(child, f"{key}.{index}")]
        if isinstance(module, nn.Linear):
            self.weights[key + ".weight"] = module.weight.detach().cpu().numpy().T
            self.weights[key + ".bias"] = (module.bias.detach().cpu().numpy()
                                           if module.bias is not None else np.float32(0))
            return [("linear", key)]
        if isinstance(module, nn.BatchNorm1d):
            scale = module.weight.detach() / (module.running_var + module.eps).sqrt()
            self.weights[key + ".scale"] = scale.cpu().numpy()
            self.weights[key + ".bias"] = (module.bias.detach() - module.running_mean * scale).cpu().numpy()
            return [("affine", key)]
        if isinstance(module, nn.LeakyReLU):
            return [("leaky_relu", module.negative_slope)]
        if isinstance(module, nn.LogSoftmax) and module.dim == -1:
            return [("log_softmax", None)]
        raise ValueError(f"{key} uses an unsupported layer: {type(module).__name__}")

    def block(self, module, key):
        is_residual = hasattr(module, "shortcut_op")
        simple = module.kp_conv if is_residual else module
        conv = simple.kp_conv
        if conv.add_one or conv.KP_influence != "linear" or conv.aggregation_mode != "sum":
            raise ValueError(f"{key} uses an unsupported KPConv variant.")
        self.weights[key + ".points"] = conv.K_points.detach().cpu().numpy()
        self.weights[key + ".weight"] = conv.weight.detach().cpu().numpy()
        return {
            "key": key,
            "extent": conv.point_influence,
            "stride": simple.sampler._grid_size if simple.sampler else None,
            "neighbors": simple.neighbour_finder._max_num_neighbors,
            "radius": simple.neighbour_finder._radius,
            "before": self.layers(getattr(module, "unary_1", None), key + ".before"),
            "after": (self.layers(simple.bn, key + ".norm") + self.layers(simple.activation, key + ".activation")
                      + self.layers(getattr(module, "unary_2", None), key + ".after")),
            "residual": self.layers(module.shortcut_op, key + ".skip") if is_residual else None,
        }

    def network(self, model):
        if (len(model.down_modules_1) != len(model.down_modules_2)
                or len(model.up_modules) != len(model.down_modules_1) - 1
                or type(model.inner_modules[0]).__name__ != "Identity"
                or any(stage.upsample_op.k != 1 for stage in model.up_modules)):
            raise ValueError("This checkpoint uses an unsupported encoder or decoder layout.")
        network = {}
        for side, modules in (("a", model.down_modules_1), ("b", model.down_modules_2)):
            network[side] = [[self.block(block, f"{side}.{index}.{number}")
                              for number, block in enumerate(stage.blocks)] for index, stage in enumerate(modules)]
        network["up"] = [self.layers(stage.nn, f"up.{index}") for index, stage in enumerate(model.up_modules)]
        network["output"] = self.layers(model.FC_layer, "fc") + self.layers(model.prototypes_cd, "prototypes")
        return network


def export(run, output):
    labeler = SonarLabeler(run, device="cpu")
    exporter = ModelExport()
    network = exporter.network(labeler.model)
    config = {
        "format": 1,
        "checkpoint": labeler.checkpoint_id,
        "fingerprint": labeler.fingerprint,
        "names": labeler.names,
        "mapping": labeler.mapping.tolist(),
        "threshold": labeler.threshold,
        "grid_size": labeler.grid_size,
        "radius": labeler.radius,
        "network": network,
    }
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.with_suffix(".tmp").open("wb") as stream:
        np.savez_compressed(stream, config=np.frombuffer(json.dumps(config).encode("utf-8"), dtype=np.uint8),
                            **exporter.weights)
    output.with_suffix(".tmp").replace(output)


def main():
    parser = argparse.ArgumentParser(description="Export a DC3DCD checkpoint for standalone desktop inference.")
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export(args.run, args.output)


if __name__ == "__main__":
    main()
