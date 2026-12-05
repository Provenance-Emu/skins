export const STD_PARTS = {
    "std.faceButton": {
        "params": {
            "input": {
                "type": "string"
            },
            "label": {
                "type": "string",
                "default": ""
            },
            "top": {
                "type": "color",
                "default": "#755CA8"
            },
            "bottom": {
                "type": "color",
                "default": "#3D2B66"
            },
            "glow": {
                "type": "color",
                "default": "#9E7AF2"
            },
            "labelColor": {
                "type": "color",
                "default": "#FFFFFFE6"
            },
            "shape": {
                "type": "shape",
                "default": {
                    "kind": "ellipse"
                }
            }
        },
        "node": {
            "type": "control",
            "kind": "button",
            "input": "@input",
            "states": {
                "pressed": {
                    "scale": 0.92,
                    "patch": [
                        {
                            "target": "#body",
                            "fills": [
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        1
                                    ],
                                    "stops": [
                                        [
                                            "@bottom",
                                            0
                                        ],
                                        [
                                            "@top",
                                            1
                                        ]
                                    ]
                                },
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        0.5
                                    ],
                                    "stops": [
                                        [
                                            "#FFFFFF57",
                                            0
                                        ],
                                        [
                                            "#FFFFFF00",
                                            1
                                        ]
                                    ]
                                }
                            ]
                        }
                    ]
                }
            },
            "children": [
                {
                    "type": "shape",
                    "id": "body",
                    "shape": "@shape",
                    "fills": [
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                1
                            ],
                            "stops": [
                                [
                                    "@top",
                                    0
                                ],
                                [
                                    "@bottom",
                                    1
                                ]
                            ]
                        },
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                0.5
                            ],
                            "stops": [
                                [
                                    "#FFFFFF57",
                                    0
                                ],
                                [
                                    "#FFFFFF00",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#FFFFFF80",
                            "width": 1,
                            "align": "inner"
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000059",
                            "radius": 3,
                            "offset": [
                                0,
                                2
                            ]
                        },
                        {
                            "type": "shadow",
                            "color": "@glow",
                            "opacity": 0.35,
                            "radius": 4,
                            "offset": [
                                0,
                                0
                            ]
                        }
                    ]
                },
                {
                    "type": "text",
                    "text": "@label",
                    "font": {
                        "size": 11,
                        "weight": "bold"
                    },
                    "color": "@labelColor",
                    "align": "center"
                }
            ]
        }
    },
    "std.kidneyButton": {
        "params": {
            "input": {
                "type": "string"
            },
            "label": {
                "type": "string",
                "default": ""
            },
            "top": {
                "type": "color",
                "default": "#755CA8"
            },
            "bottom": {
                "type": "color",
                "default": "#3D2B66"
            },
            "glow": {
                "type": "color",
                "default": "#9E7AF2"
            },
            "labelColor": {
                "type": "color",
                "default": "#FFFFFFE6"
            },
            "shape": {
                "type": "shape",
                "default": {
                    "kind": "kidney"
                }
            }
        },
        "node": {
            "type": "control",
            "kind": "button",
            "input": "@input",
            "states": {
                "pressed": {
                    "scale": 0.92,
                    "patch": [
                        {
                            "target": "#body",
                            "fills": [
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        1
                                    ],
                                    "stops": [
                                        [
                                            "@bottom",
                                            0
                                        ],
                                        [
                                            "@top",
                                            1
                                        ]
                                    ]
                                },
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        0.5
                                    ],
                                    "stops": [
                                        [
                                            "#FFFFFF57",
                                            0
                                        ],
                                        [
                                            "#FFFFFF00",
                                            1
                                        ]
                                    ]
                                }
                            ]
                        }
                    ]
                }
            },
            "children": [
                {
                    "type": "shape",
                    "id": "body",
                    "shape": "@shape",
                    "fills": [
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                1
                            ],
                            "stops": [
                                [
                                    "@top",
                                    0
                                ],
                                [
                                    "@bottom",
                                    1
                                ]
                            ]
                        },
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                0.5
                            ],
                            "stops": [
                                [
                                    "#FFFFFF57",
                                    0
                                ],
                                [
                                    "#FFFFFF00",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#FFFFFF80",
                            "width": 1,
                            "align": "inner"
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000059",
                            "radius": 3,
                            "offset": [
                                0,
                                2
                            ]
                        },
                        {
                            "type": "shadow",
                            "color": "@glow",
                            "opacity": 0.35,
                            "radius": 4,
                            "offset": [
                                0,
                                0
                            ]
                        }
                    ]
                },
                {
                    "type": "text",
                    "text": "@label",
                    "font": {
                        "size": 11,
                        "weight": "bold"
                    },
                    "color": "@labelColor",
                    "align": "center"
                }
            ]
        }
    },
    "std.pill": {
        "params": {
            "input": {
                "type": "string"
            },
            "label": {
                "type": "string",
                "default": ""
            },
            "top": {
                "type": "color",
                "default": "#755CA8"
            },
            "bottom": {
                "type": "color",
                "default": "#3D2B66"
            },
            "glow": {
                "type": "color",
                "default": "#9E7AF2"
            },
            "labelColor": {
                "type": "color",
                "default": "#FFFFFFE6"
            },
            "shape": {
                "type": "shape",
                "default": {
                    "kind": "capsule"
                }
            }
        },
        "node": {
            "type": "control",
            "kind": "button",
            "input": "@input",
            "states": {
                "pressed": {
                    "scale": 0.92,
                    "patch": [
                        {
                            "target": "#body",
                            "fills": [
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        1
                                    ],
                                    "stops": [
                                        [
                                            "@bottom",
                                            0
                                        ],
                                        [
                                            "@top",
                                            1
                                        ]
                                    ]
                                },
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        0.5
                                    ],
                                    "stops": [
                                        [
                                            "#FFFFFF57",
                                            0
                                        ],
                                        [
                                            "#FFFFFF00",
                                            1
                                        ]
                                    ]
                                }
                            ]
                        }
                    ]
                }
            },
            "children": [
                {
                    "type": "shape",
                    "id": "body",
                    "shape": "@shape",
                    "fills": [
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                1
                            ],
                            "stops": [
                                [
                                    "@top",
                                    0
                                ],
                                [
                                    "@bottom",
                                    1
                                ]
                            ]
                        },
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                0.5
                            ],
                            "stops": [
                                [
                                    "#FFFFFF57",
                                    0
                                ],
                                [
                                    "#FFFFFF00",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#FFFFFF80",
                            "width": 1,
                            "align": "inner"
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000059",
                            "radius": 3,
                            "offset": [
                                0,
                                2
                            ]
                        },
                        {
                            "type": "shadow",
                            "color": "@glow",
                            "opacity": 0.35,
                            "radius": 4,
                            "offset": [
                                0,
                                0
                            ]
                        }
                    ]
                },
                {
                    "type": "text",
                    "text": "@label",
                    "font": {
                        "size": 11,
                        "weight": "bold"
                    },
                    "color": "@labelColor",
                    "align": "center"
                }
            ]
        }
    },
    "std.triggerBar": {
        "params": {
            "input": {
                "type": "string"
            },
            "label": {
                "type": "string",
                "default": ""
            },
            "kind": {
                "type": "string",
                "default": "trigger"
            },
            "taper": {
                "type": "number",
                "default": 0.14
            },
            "top": {
                "type": "color",
                "default": "#755CA8"
            },
            "bottom": {
                "type": "color",
                "default": "#3D2B66"
            },
            "labelColor": {
                "type": "color",
                "default": "#FFFFFFE6"
            }
        },
        "node": {
            "type": "control",
            "kind": "@kind",
            "input": "@input",
            "states": {
                "pressed": {
                    "scale": 0.92
                }
            },
            "children": [
                {
                    "type": "shape",
                    "shape": {
                        "kind": "trapezoid",
                        "taper": "@taper"
                    },
                    "fills": [
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                1
                            ],
                            "stops": [
                                [
                                    "@top",
                                    0
                                ],
                                [
                                    "@bottom",
                                    1
                                ]
                            ]
                        },
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                0.5
                            ],
                            "stops": [
                                [
                                    "#FFFFFF57",
                                    0
                                ],
                                [
                                    "#FFFFFF00",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#FFFFFF80",
                            "width": 1,
                            "align": "inner"
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000059",
                            "radius": 3,
                            "offset": [
                                0,
                                2
                            ]
                        }
                    ]
                },
                {
                    "type": "text",
                    "text": "@label",
                    "font": {
                        "size": 11,
                        "weight": "bold"
                    },
                    "color": "@labelColor",
                    "align": "center"
                }
            ]
        }
    },
    "std.dpad": {
        "params": {
            "up": {
                "type": "string",
                "default": "up"
            },
            "down": {
                "type": "string",
                "default": "down"
            },
            "left": {
                "type": "string",
                "default": "left"
            },
            "right": {
                "type": "string",
                "default": "right"
            },
            "top": {
                "type": "color",
                "default": "#755CA8"
            },
            "bottom": {
                "type": "color",
                "default": "#3D2B66"
            },
            "glow": {
                "type": "color",
                "default": "#9E7AF2"
            },
            "arrowColor": {
                "type": "color",
                "default": "#FFFFFFD9"
            }
        },
        "node": {
            "type": "control",
            "kind": "dpad",
            "input": {
                "up": "@up",
                "down": "@down",
                "left": "@left",
                "right": "@right"
            },
            "effects": [
                {
                    "type": "shadow",
                    "color": "#00000066",
                    "radius": 3,
                    "offset": [
                        0,
                        2
                    ]
                }
            ],
            "states": {
                "pressed.up": {
                    "patch": [
                        {
                            "target": "#arrow[0]",
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@glow"
                                }
                            ]
                        }
                    ]
                },
                "pressed.right": {
                    "patch": [
                        {
                            "target": "#arrow[1]",
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@glow"
                                }
                            ]
                        }
                    ]
                },
                "pressed.down": {
                    "patch": [
                        {
                            "target": "#arrow[2]",
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@glow"
                                }
                            ]
                        }
                    ]
                },
                "pressed.left": {
                    "patch": [
                        {
                            "target": "#arrow[3]",
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@glow"
                                }
                            ]
                        }
                    ]
                }
            },
            "children": [
                {
                    "type": "shape",
                    "shape": {
                        "kind": "ellipse"
                    },
                    "fills": [
                        {
                            "type": "radial",
                            "center": [
                                0.4,
                                0.34
                            ],
                            "radius": 0.7,
                            "stops": [
                                [
                                    "@top",
                                    0.9,
                                    0
                                ],
                                [
                                    "@bottom",
                                    0.95,
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "@glow",
                            "opacity": 0.55,
                            "width": 2,
                            "align": "inner"
                        }
                    ]
                },
                {
                    "type": "shape",
                    "id": "cross",
                    "layout": {
                        "inset": "14%"
                    },
                    "shape": {
                        "kind": "cross",
                        "armRatio": 0.34,
                        "cornerRadius": 4
                    },
                    "fills": [
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                1
                            ],
                            "stops": [
                                [
                                    "@bottom",
                                    0
                                ],
                                [
                                    "@top",
                                    1
                                ]
                            ]
                        }
                    ]
                },
                {
                    "type": "shape",
                    "id": "arrow",
                    "shape": {
                        "kind": "polygon",
                        "sides": 3,
                        "rotation": -90
                    },
                    "layout": {
                        "size": {
                            "width": "15.6%",
                            "height": "15.6%"
                        },
                        "anchor": {
                            "x": "center",
                            "y": "center"
                        },
                        "offset": {
                            "y": "-26.5%"
                        }
                    },
                    "repeat": {
                        "count": 4,
                        "rotate": 90,
                        "pivot": "parent"
                    },
                    "fills": [
                        {
                            "type": "solid",
                            "color": "@arrowColor"
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#0000004D",
                            "radius": 1,
                            "offset": [
                                0,
                                1
                            ]
                        }
                    ]
                }
            ]
        }
    },
    "std.stick": {
        "params": {
            "input": {
                "type": "string"
            },
            "knob": {
                "type": "length",
                "default": {
                    "frac": 0.5
                }
            },
            "top": {
                "type": "color",
                "default": "#755CA8"
            },
            "bottom": {
                "type": "color",
                "default": "#3D2B66"
            },
            "glow": {
                "type": "color",
                "default": "#9E7AF2"
            }
        },
        "node": {
            "type": "control",
            "kind": "thumbstick",
            "input": "@input",
            "children": [
                {
                    "type": "shape",
                    "role": "base",
                    "shape": {
                        "kind": "ellipse"
                    },
                    "fills": [
                        {
                            "type": "radial",
                            "center": [
                                0.5,
                                0.5
                            ],
                            "radius": 0.53,
                            "stops": [
                                [
                                    "#00000059",
                                    0
                                ],
                                [
                                    "@glow",
                                    0.28,
                                    1
                                ]
                            ]
                        }
                    ]
                },
                {
                    "type": "shape",
                    "role": "base",
                    "shape": {
                        "kind": "polygon",
                        "sides": 8,
                        "rotation": -22.5
                    },
                    "layout": {
                        "inset": 6
                    },
                    "strokes": [
                        {
                            "color": "@glow",
                            "opacity": 0.6,
                            "width": 2
                        }
                    ]
                },
                {
                    "type": "shape",
                    "role": "knob",
                    "shape": {
                        "kind": "ellipse"
                    },
                    "layout": {
                        "size": {
                            "width": "@knob",
                            "height": "@knob"
                        },
                        "anchor": {
                            "x": "center",
                            "y": "center"
                        }
                    },
                    "fills": [
                        {
                            "type": "radial",
                            "center": [
                                0.38,
                                0.3
                            ],
                            "radius": 0.6,
                            "stops": [
                                [
                                    "@top",
                                    0
                                ],
                                [
                                    "@bottom",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#00000040",
                            "width": 1.5
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000080",
                            "radius": 4,
                            "offset": [
                                0,
                                2
                            ]
                        }
                    ]
                }
            ]
        }
    },
    "std.stickWithClick": {
        "params": {
            "input": {
                "type": "string"
            },
            "click": {
                "type": "string"
            },
            "knob": {
                "type": "length",
                "default": {
                    "frac": 0.5
                }
            },
            "top": {
                "type": "color",
                "default": "#755CA8"
            },
            "bottom": {
                "type": "color",
                "default": "#3D2B66"
            },
            "glow": {
                "type": "color",
                "default": "#9E7AF2"
            }
        },
        "node": {
            "type": "control",
            "kind": "thumbstick",
            "input": "@input",
            "click": "@click",
            "children": [
                {
                    "type": "shape",
                    "role": "base",
                    "shape": {
                        "kind": "ellipse"
                    },
                    "fills": [
                        {
                            "type": "radial",
                            "center": [
                                0.5,
                                0.5
                            ],
                            "radius": 0.53,
                            "stops": [
                                [
                                    "#00000059",
                                    0
                                ],
                                [
                                    "@glow",
                                    0.28,
                                    1
                                ]
                            ]
                        }
                    ]
                },
                {
                    "type": "shape",
                    "role": "base",
                    "shape": {
                        "kind": "polygon",
                        "sides": 8,
                        "rotation": -22.5
                    },
                    "layout": {
                        "inset": 6
                    },
                    "strokes": [
                        {
                            "color": "@glow",
                            "opacity": 0.6,
                            "width": 2
                        }
                    ]
                },
                {
                    "type": "shape",
                    "role": "knob",
                    "shape": {
                        "kind": "ellipse"
                    },
                    "layout": {
                        "size": {
                            "width": "@knob",
                            "height": "@knob"
                        },
                        "anchor": {
                            "x": "center",
                            "y": "center"
                        }
                    },
                    "fills": [
                        {
                            "type": "radial",
                            "center": [
                                0.38,
                                0.3
                            ],
                            "radius": 0.6,
                            "stops": [
                                [
                                    "@top",
                                    0
                                ],
                                [
                                    "@bottom",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#00000040",
                            "width": 1.5
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000080",
                            "radius": 4,
                            "offset": [
                                0,
                                2
                            ]
                        }
                    ]
                }
            ]
        }
    },
    "std.keypadKey": {
        "params": {
            "input": {
                "type": "string"
            },
            "label": {
                "type": "string",
                "default": ""
            },
            "color": {
                "type": "color",
                "default": "#3D2B66"
            },
            "labelColor": {
                "type": "color",
                "default": "#FFFFFFE6"
            },
            "cornerRadius": {
                "type": "length",
                "default": {
                    "pt": 6
                }
            }
        },
        "node": {
            "type": "control",
            "kind": "button",
            "input": "@input",
            "states": {
                "pressed": {
                    "scale": 0.94,
                    "patch": [
                        {
                            "target": "#body",
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@color",
                                    "opacity": 0.7
                                }
                            ]
                        }
                    ]
                }
            },
            "children": [
                {
                    "type": "shape",
                    "id": "body",
                    "shape": {
                        "kind": "rect",
                        "cornerRadius": "@cornerRadius"
                    },
                    "fills": [
                        {
                            "type": "solid",
                            "color": "@color"
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#FFFFFF80",
                            "width": 1,
                            "align": "inner"
                        }
                    ]
                },
                {
                    "type": "text",
                    "text": "@label",
                    "font": {
                        "size": 14,
                        "weight": "semibold"
                    },
                    "color": "@labelColor",
                    "align": "center"
                }
            ]
        }
    },
    "std.vmu": {
        "params": {
            "source": {
                "type": "string",
                "default": "vmu.p1"
            },
            "body": {
                "type": "color",
                "default": "#2B2D31"
            },
            "bodyShade": {
                "type": "color",
                "default": "#1C1D20"
            },
            "window": {
                "type": "color",
                "default": "#3A2A10"
            },
            "glass": {
                "type": "number",
                "default": 1
            },
            "buttons": {
                "type": "number",
                "default": 0
            }
        },
        "node": {
            "type": "group",
            "children": [
                {
                    "type": "shape",
                    "id": "body",
                    "shape": {
                        "kind": "rect",
                        "cornerRadius": 12
                    },
                    "fills": [
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                1
                            ],
                            "stops": [
                                [
                                    "@body",
                                    0
                                ],
                                [
                                    "@bodyShade",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#FFFFFF24",
                            "width": 1,
                            "align": "inner"
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000073",
                            "radius": 4,
                            "offset": [
                                0,
                                2
                            ]
                        }
                    ]
                },
                {
                    "type": "group",
                    "id": "screen",
                    "layout": {
                        "size": {
                            "width": "84%"
                        },
                        "aspect": 1.4,
                        "anchor": {
                            "x": "center",
                            "y": "top"
                        },
                        "offset": {
                            "y": "8%"
                        }
                    },
                    "children": [
                        {
                            "type": "shape",
                            "id": "window",
                            "shape": {
                                "kind": "rect",
                                "cornerRadius": 5
                            },
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@window"
                                }
                            ],
                            "strokes": [
                                {
                                    "color": "#00000099",
                                    "width": 1,
                                    "align": "inner"
                                }
                            ]
                        },
                        {
                            "type": "screen",
                            "id": "lcd",
                            "source": "@source",
                            "sampling": "nearest",
                            "layout": {
                                "size": {
                                    "width": "90%"
                                }
                            }
                        },
                        {
                            "type": "shape",
                            "id": "glass",
                            "opacity": "@glass",
                            "shape": {
                                "kind": "rect",
                                "cornerRadius": 5
                            },
                            "fills": [
                                {
                                    "type": "linear",
                                    "start": [
                                        0,
                                        0
                                    ],
                                    "end": [
                                        1,
                                        1
                                    ],
                                    "stops": [
                                        [
                                            "#FFFFFF30",
                                            0
                                        ],
                                        [
                                            "#FFFFFF00",
                                            0.5
                                        ]
                                    ]
                                }
                            ]
                        }
                    ]
                },
                {
                    "type": "group",
                    "id": "keys",
                    "opacity": "@buttons",
                    "layout": {
                        "size": {
                            "width": "80%"
                        },
                        "aspect": 2.2,
                        "anchor": {
                            "x": "center",
                            "y": "bottom"
                        },
                        "offset": {
                            "y": "-6%"
                        }
                    },
                    "children": [
                        {
                            "type": "shape",
                            "shape": {
                                "kind": "cross",
                                "armRatio": 0.34
                            },
                            "layout": {
                                "frame": [
                                    "2%",
                                    "12%",
                                    "34%",
                                    "75%"
                                ]
                            },
                            "fills": [
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        1
                                    ],
                                    "stops": [
                                        [
                                            "#F4F4F6",
                                            0
                                        ],
                                        [
                                            "#C9CAD0",
                                            1
                                        ]
                                    ]
                                }
                            ],
                            "strokes": [
                                {
                                    "color": "#00000059",
                                    "width": 1,
                                    "align": "inner"
                                }
                            ]
                        },
                        {
                            "type": "shape",
                            "shape": {
                                "kind": "capsule"
                            },
                            "layout": {
                                "frame": [
                                    "42%",
                                    "4%",
                                    "12%",
                                    "14%"
                                ]
                            },
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "#C9CAD0"
                                }
                            ]
                        },
                        {
                            "type": "shape",
                            "shape": {
                                "kind": "capsule"
                            },
                            "layout": {
                                "frame": [
                                    "58%",
                                    "4%",
                                    "12%",
                                    "14%"
                                ]
                            },
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "#C9CAD0"
                                }
                            ]
                        },
                        {
                            "type": "shape",
                            "shape": {
                                "kind": "ellipse"
                            },
                            "layout": {
                                "frame": [
                                    "53%",
                                    "46.2%",
                                    "18%",
                                    "39.6%"
                                ]
                            },
                            "fills": [
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        1
                                    ],
                                    "stops": [
                                        [
                                            "#F4F4F6",
                                            0
                                        ],
                                        [
                                            "#C9CAD0",
                                            1
                                        ]
                                    ]
                                }
                            ],
                            "strokes": [
                                {
                                    "color": "#00000059",
                                    "width": 1,
                                    "align": "inner"
                                }
                            ]
                        },
                        {
                            "type": "shape",
                            "shape": {
                                "kind": "ellipse"
                            },
                            "layout": {
                                "frame": [
                                    "77%",
                                    "24.2%",
                                    "18%",
                                    "39.6%"
                                ]
                            },
                            "fills": [
                                {
                                    "type": "linear",
                                    "start": [
                                        0.5,
                                        0
                                    ],
                                    "end": [
                                        0.5,
                                        1
                                    ],
                                    "stops": [
                                        [
                                            "#F4F4F6",
                                            0
                                        ],
                                        [
                                            "#C9CAD0",
                                            1
                                        ]
                                    ]
                                }
                            ],
                            "strokes": [
                                {
                                    "color": "#00000059",
                                    "width": 1,
                                    "align": "inner"
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    },
    "std.arcadeService": {
        "params": {
            "coin": {
                "type": "string",
                "default": "arcade.coin1"
            },
            "body": {
                "type": "color",
                "default": "#2A2B31"
            },
            "bodyShade": {
                "type": "color",
                "default": "#17181C"
            },
            "button": {
                "type": "color",
                "default": "#454852"
            },
            "coinColor": {
                "type": "color",
                "default": "#C8902A"
            },
            "labelColor": {
                "type": "color",
                "default": "#FFFFFFE6"
            }
        },
        "node": {
            "type": "group",
            "children": [
                {
                    "type": "shape",
                    "id": "plate",
                    "shape": {
                        "kind": "rect",
                        "cornerRadius": 10
                    },
                    "fills": [
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                1
                            ],
                            "stops": [
                                [
                                    "@body",
                                    0
                                ],
                                [
                                    "@bodyShade",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#FFFFFF24",
                            "width": 1,
                            "align": "inner"
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000073",
                            "radius": 4,
                            "offset": [
                                0,
                                2
                            ]
                        }
                    ]
                },
                {
                    "type": "control",
                    "id": "coin",
                    "kind": "button",
                    "input": "@coin",
                    "layout": {
                        "frame": [
                            "4%",
                            "14%",
                            "38%",
                            "72%"
                        ]
                    },
                    "states": {
                        "pressed": {
                            "scale": 0.94,
                            "patch": [
                                {
                                    "target": "#coinFace",
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "@coinColor",
                                            "opacity": 0.7
                                        }
                                    ]
                                }
                            ]
                        }
                    },
                    "children": [
                        {
                            "type": "shape",
                            "id": "coinFace",
                            "shape": {
                                "kind": "rect",
                                "cornerRadius": 7
                            },
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@coinColor"
                                }
                            ],
                            "strokes": [
                                {
                                    "color": "#FFFFFF59",
                                    "width": 1,
                                    "align": "inner"
                                }
                            ]
                        },
                        {
                            "type": "shape",
                            "id": "coinSlot",
                            "shape": {
                                "kind": "capsule"
                            },
                            "layout": {
                                "frame": [
                                    "10%",
                                    "22%",
                                    "6%",
                                    "56%"
                                ]
                            },
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "#000000A6"
                                }
                            ]
                        },
                        {
                            "type": "text",
                            "text": "COIN",
                            "font": {
                                "size": 13,
                                "weight": "semibold"
                            },
                            "color": "@labelColor",
                            "align": "center"
                        }
                    ]
                },
                {
                    "type": "control",
                    "id": "service",
                    "kind": "button",
                    "input": "arcade.service",
                    "layout": {
                        "frame": [
                            "46%",
                            "14%",
                            "24%",
                            "72%"
                        ]
                    },
                    "states": {
                        "pressed": {
                            "scale": 0.94,
                            "patch": [
                                {
                                    "target": "#serviceFace",
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "@button",
                                            "opacity": 0.7
                                        }
                                    ]
                                }
                            ]
                        }
                    },
                    "children": [
                        {
                            "type": "shape",
                            "id": "serviceFace",
                            "shape": {
                                "kind": "rect",
                                "cornerRadius": 7
                            },
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@button"
                                }
                            ],
                            "strokes": [
                                {
                                    "color": "#FFFFFF59",
                                    "width": 1,
                                    "align": "inner"
                                }
                            ]
                        },
                        {
                            "type": "text",
                            "text": "SERVICE",
                            "font": {
                                "size": 10,
                                "weight": "semibold"
                            },
                            "color": "@labelColor",
                            "align": "center"
                        }
                    ]
                },
                {
                    "type": "control",
                    "id": "test",
                    "kind": "button",
                    "input": "arcade.test",
                    "layout": {
                        "frame": [
                            "72%",
                            "14%",
                            "24%",
                            "72%"
                        ]
                    },
                    "states": {
                        "pressed": {
                            "scale": 0.94,
                            "patch": [
                                {
                                    "target": "#testFace",
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "@button",
                                            "opacity": 0.7
                                        }
                                    ]
                                }
                            ]
                        }
                    },
                    "children": [
                        {
                            "type": "shape",
                            "id": "testFace",
                            "shape": {
                                "kind": "rect",
                                "cornerRadius": 7
                            },
                            "fills": [
                                {
                                    "type": "solid",
                                    "color": "@button"
                                }
                            ],
                            "strokes": [
                                {
                                    "color": "#FFFFFF59",
                                    "width": 1,
                                    "align": "inner"
                                }
                            ]
                        },
                        {
                            "type": "text",
                            "text": "TEST",
                            "font": {
                                "size": 11,
                                "weight": "semibold"
                            },
                            "color": "@labelColor",
                            "align": "center"
                        }
                    ]
                }
            ]
        }
    },
    "std.consoleSwitches": {
        "params": {
            "body": {
                "type": "color",
                "default": "#2B2420"
            },
            "bodyShade": {
                "type": "color",
                "default": "#16110E"
            },
            "lever": {
                "type": "color",
                "default": "#E4E6EA"
            },
            "leverShade": {
                "type": "color",
                "default": "#9EA3AB"
            },
            "button": {
                "type": "color",
                "default": "#4A4B52"
            },
            "labelColor": {
                "type": "color",
                "default": "#FFFFFFE6"
            }
        },
        "node": {
            "type": "group",
            "children": [
                {
                    "type": "shape",
                    "id": "plate",
                    "shape": {
                        "kind": "rect",
                        "cornerRadius": 10
                    },
                    "fills": [
                        {
                            "type": "linear",
                            "start": [
                                0.5,
                                0
                            ],
                            "end": [
                                0.5,
                                1
                            ],
                            "stops": [
                                [
                                    "@body",
                                    0
                                ],
                                [
                                    "@bodyShade",
                                    1
                                ]
                            ]
                        }
                    ],
                    "strokes": [
                        {
                            "color": "#FFFFFF24",
                            "width": 1,
                            "align": "inner"
                        }
                    ],
                    "effects": [
                        {
                            "type": "shadow",
                            "color": "#00000073",
                            "radius": 4,
                            "offset": [
                                0,
                                2
                            ]
                        }
                    ]
                },
                {
                    "type": "group",
                    "id": "row",
                    "layout": {
                        "inset": 6
                    },
                    "stack": {
                        "axis": "horizontal",
                        "spacing": 4,
                        "align": "center",
                        "distribute": "spaceBetween"
                    },
                    "children": [
                        {
                            "type": "control",
                            "id": "difficultyLeft",
                            "kind": "switch",
                            "input": "console.difficulty.left",
                            "layout": {
                                "size": {
                                    "width": 52,
                                    "height": "100%"
                                }
                            },
                            "states": {
                                "on": {
                                    "patch": [
                                        {
                                            "target": "#difficultyLeftLeverB",
                                            "opacity": 0
                                        },
                                        {
                                            "target": "#difficultyLeftLeverA",
                                            "opacity": 1
                                        }
                                    ]
                                },
                                "pressed": {
                                    "scale": 0.96
                                }
                            },
                            "children": [
                                {
                                    "type": "shape",
                                    "id": "difficultyLeftSlot",
                                    "shape": {
                                        "kind": "capsule"
                                    },
                                    "layout": {
                                        "frame": [
                                            "38%",
                                            "12%",
                                            "24%",
                                            "56%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "#000000B3"
                                        }
                                    ]
                                },
                                {
                                    "type": "shape",
                                    "id": "difficultyLeftLeverB",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 3
                                    },
                                    "layout": {
                                        "frame": [
                                            "28%",
                                            "46%",
                                            "44%",
                                            "24%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "linear",
                                            "start": [
                                                0.5,
                                                0
                                            ],
                                            "end": [
                                                0.5,
                                                1
                                            ],
                                            "stops": [
                                                [
                                                    "@lever",
                                                    0
                                                ],
                                                [
                                                    "@leverShade",
                                                    1
                                                ]
                                            ]
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#00000066",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ]
                                },
                                {
                                    "type": "shape",
                                    "id": "difficultyLeftLeverA",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 3
                                    },
                                    "layout": {
                                        "frame": [
                                            "28%",
                                            "10%",
                                            "44%",
                                            "24%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "linear",
                                            "start": [
                                                0.5,
                                                0
                                            ],
                                            "end": [
                                                0.5,
                                                1
                                            ],
                                            "stops": [
                                                [
                                                    "@lever",
                                                    0
                                                ],
                                                [
                                                    "@leverShade",
                                                    1
                                                ]
                                            ]
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#00000066",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ],
                                    "opacity": 0
                                },
                                {
                                    "type": "text",
                                    "text": "A",
                                    "font": {
                                        "size": 7,
                                        "weight": "bold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "opacity": 0.7,
                                    "layout": {
                                        "frame": [
                                            "68%",
                                            "8%",
                                            "30%",
                                            "20%"
                                        ]
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": "B",
                                    "font": {
                                        "size": 7,
                                        "weight": "bold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "opacity": 0.7,
                                    "layout": {
                                        "frame": [
                                            "68%",
                                            "48%",
                                            "30%",
                                            "20%"
                                        ]
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": "L DIFF",
                                    "font": {
                                        "size": 8,
                                        "weight": "semibold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "layout": {
                                        "frame": [
                                            "0%",
                                            "74%",
                                            "100%",
                                            "22%"
                                        ]
                                    }
                                }
                            ]
                        },
                        {
                            "type": "control",
                            "id": "tvType",
                            "kind": "switch",
                            "input": "console.tvType",
                            "layout": {
                                "size": {
                                    "width": 52,
                                    "height": "100%"
                                }
                            },
                            "states": {
                                "on": {
                                    "patch": [
                                        {
                                            "target": "#tvTypeLeverB",
                                            "opacity": 0
                                        },
                                        {
                                            "target": "#tvTypeLeverA",
                                            "opacity": 1
                                        }
                                    ]
                                },
                                "pressed": {
                                    "scale": 0.96
                                }
                            },
                            "children": [
                                {
                                    "type": "shape",
                                    "id": "tvTypeSlot",
                                    "shape": {
                                        "kind": "capsule"
                                    },
                                    "layout": {
                                        "frame": [
                                            "38%",
                                            "12%",
                                            "24%",
                                            "56%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "#000000B3"
                                        }
                                    ]
                                },
                                {
                                    "type": "shape",
                                    "id": "tvTypeLeverB",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 3
                                    },
                                    "layout": {
                                        "frame": [
                                            "28%",
                                            "46%",
                                            "44%",
                                            "24%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "linear",
                                            "start": [
                                                0.5,
                                                0
                                            ],
                                            "end": [
                                                0.5,
                                                1
                                            ],
                                            "stops": [
                                                [
                                                    "@lever",
                                                    0
                                                ],
                                                [
                                                    "@leverShade",
                                                    1
                                                ]
                                            ]
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#00000066",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ]
                                },
                                {
                                    "type": "shape",
                                    "id": "tvTypeLeverA",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 3
                                    },
                                    "layout": {
                                        "frame": [
                                            "28%",
                                            "10%",
                                            "44%",
                                            "24%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "linear",
                                            "start": [
                                                0.5,
                                                0
                                            ],
                                            "end": [
                                                0.5,
                                                1
                                            ],
                                            "stops": [
                                                [
                                                    "@lever",
                                                    0
                                                ],
                                                [
                                                    "@leverShade",
                                                    1
                                                ]
                                            ]
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#00000066",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ],
                                    "opacity": 0
                                },
                                {
                                    "type": "text",
                                    "text": "COL",
                                    "font": {
                                        "size": 7,
                                        "weight": "bold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "opacity": 0.7,
                                    "layout": {
                                        "frame": [
                                            "68%",
                                            "8%",
                                            "30%",
                                            "20%"
                                        ]
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": "B·W",
                                    "font": {
                                        "size": 7,
                                        "weight": "bold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "opacity": 0.7,
                                    "layout": {
                                        "frame": [
                                            "68%",
                                            "48%",
                                            "30%",
                                            "20%"
                                        ]
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": "TV TYPE",
                                    "font": {
                                        "size": 8,
                                        "weight": "semibold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "layout": {
                                        "frame": [
                                            "0%",
                                            "74%",
                                            "100%",
                                            "22%"
                                        ]
                                    }
                                }
                            ]
                        },
                        {
                            "type": "control",
                            "id": "start",
                            "kind": "button",
                            "input": "console.start",
                            "layout": {
                                "size": {
                                    "width": 52,
                                    "height": "100%"
                                }
                            },
                            "states": {
                                "pressed": {
                                    "scale": 0.94,
                                    "patch": [
                                        {
                                            "target": "#startFace",
                                            "fills": [
                                                {
                                                    "type": "solid",
                                                    "color": "@button",
                                                    "opacity": 0.7
                                                }
                                            ]
                                        }
                                    ]
                                }
                            },
                            "children": [
                                {
                                    "type": "shape",
                                    "id": "startFace",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 6
                                    },
                                    "layout": {
                                        "frame": [
                                            "10%",
                                            "12%",
                                            "80%",
                                            "56%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "@button"
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#FFFFFF40",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ]
                                },
                                {
                                    "type": "text",
                                    "text": "START",
                                    "font": {
                                        "size": 8,
                                        "weight": "semibold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "layout": {
                                        "frame": [
                                            "0%",
                                            "74%",
                                            "100%",
                                            "22%"
                                        ]
                                    }
                                }
                            ]
                        },
                        {
                            "type": "control",
                            "id": "pause",
                            "kind": "button",
                            "input": "console.pause",
                            "layout": {
                                "size": {
                                    "width": 52,
                                    "height": "100%"
                                }
                            },
                            "states": {
                                "pressed": {
                                    "scale": 0.94,
                                    "patch": [
                                        {
                                            "target": "#pauseFace",
                                            "fills": [
                                                {
                                                    "type": "solid",
                                                    "color": "@button",
                                                    "opacity": 0.7
                                                }
                                            ]
                                        }
                                    ]
                                }
                            },
                            "children": [
                                {
                                    "type": "shape",
                                    "id": "pauseFace",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 6
                                    },
                                    "layout": {
                                        "frame": [
                                            "10%",
                                            "12%",
                                            "80%",
                                            "56%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "@button"
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#FFFFFF40",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ]
                                },
                                {
                                    "type": "text",
                                    "text": "PAUSE",
                                    "font": {
                                        "size": 8,
                                        "weight": "semibold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "layout": {
                                        "frame": [
                                            "0%",
                                            "74%",
                                            "100%",
                                            "22%"
                                        ]
                                    }
                                }
                            ]
                        },
                        {
                            "type": "control",
                            "id": "select",
                            "kind": "button",
                            "input": "console.select",
                            "layout": {
                                "size": {
                                    "width": 52,
                                    "height": "100%"
                                }
                            },
                            "states": {
                                "pressed": {
                                    "scale": 0.94,
                                    "patch": [
                                        {
                                            "target": "#selectFace",
                                            "fills": [
                                                {
                                                    "type": "solid",
                                                    "color": "@button",
                                                    "opacity": 0.7
                                                }
                                            ]
                                        }
                                    ]
                                }
                            },
                            "children": [
                                {
                                    "type": "shape",
                                    "id": "selectFace",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 6
                                    },
                                    "layout": {
                                        "frame": [
                                            "10%",
                                            "12%",
                                            "80%",
                                            "56%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "@button"
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#FFFFFF40",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ]
                                },
                                {
                                    "type": "text",
                                    "text": "SELECT",
                                    "font": {
                                        "size": 8,
                                        "weight": "semibold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "layout": {
                                        "frame": [
                                            "0%",
                                            "74%",
                                            "100%",
                                            "22%"
                                        ]
                                    }
                                }
                            ]
                        },
                        {
                            "type": "control",
                            "id": "reset",
                            "kind": "button",
                            "input": "console.reset",
                            "layout": {
                                "size": {
                                    "width": 52,
                                    "height": "100%"
                                }
                            },
                            "states": {
                                "pressed": {
                                    "scale": 0.94,
                                    "patch": [
                                        {
                                            "target": "#resetFace",
                                            "fills": [
                                                {
                                                    "type": "solid",
                                                    "color": "@button",
                                                    "opacity": 0.7
                                                }
                                            ]
                                        }
                                    ]
                                }
                            },
                            "children": [
                                {
                                    "type": "shape",
                                    "id": "resetFace",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 6
                                    },
                                    "layout": {
                                        "frame": [
                                            "10%",
                                            "12%",
                                            "80%",
                                            "56%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "@button"
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#FFFFFF40",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ]
                                },
                                {
                                    "type": "text",
                                    "text": "RESET",
                                    "font": {
                                        "size": 8,
                                        "weight": "semibold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "layout": {
                                        "frame": [
                                            "0%",
                                            "74%",
                                            "100%",
                                            "22%"
                                        ]
                                    }
                                }
                            ]
                        },
                        {
                            "type": "control",
                            "id": "difficultyRight",
                            "kind": "switch",
                            "input": "console.difficulty.right",
                            "layout": {
                                "size": {
                                    "width": 52,
                                    "height": "100%"
                                }
                            },
                            "states": {
                                "on": {
                                    "patch": [
                                        {
                                            "target": "#difficultyRightLeverB",
                                            "opacity": 0
                                        },
                                        {
                                            "target": "#difficultyRightLeverA",
                                            "opacity": 1
                                        }
                                    ]
                                },
                                "pressed": {
                                    "scale": 0.96
                                }
                            },
                            "children": [
                                {
                                    "type": "shape",
                                    "id": "difficultyRightSlot",
                                    "shape": {
                                        "kind": "capsule"
                                    },
                                    "layout": {
                                        "frame": [
                                            "38%",
                                            "12%",
                                            "24%",
                                            "56%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "solid",
                                            "color": "#000000B3"
                                        }
                                    ]
                                },
                                {
                                    "type": "shape",
                                    "id": "difficultyRightLeverB",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 3
                                    },
                                    "layout": {
                                        "frame": [
                                            "28%",
                                            "46%",
                                            "44%",
                                            "24%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "linear",
                                            "start": [
                                                0.5,
                                                0
                                            ],
                                            "end": [
                                                0.5,
                                                1
                                            ],
                                            "stops": [
                                                [
                                                    "@lever",
                                                    0
                                                ],
                                                [
                                                    "@leverShade",
                                                    1
                                                ]
                                            ]
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#00000066",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ]
                                },
                                {
                                    "type": "shape",
                                    "id": "difficultyRightLeverA",
                                    "shape": {
                                        "kind": "rect",
                                        "cornerRadius": 3
                                    },
                                    "layout": {
                                        "frame": [
                                            "28%",
                                            "10%",
                                            "44%",
                                            "24%"
                                        ]
                                    },
                                    "fills": [
                                        {
                                            "type": "linear",
                                            "start": [
                                                0.5,
                                                0
                                            ],
                                            "end": [
                                                0.5,
                                                1
                                            ],
                                            "stops": [
                                                [
                                                    "@lever",
                                                    0
                                                ],
                                                [
                                                    "@leverShade",
                                                    1
                                                ]
                                            ]
                                        }
                                    ],
                                    "strokes": [
                                        {
                                            "color": "#00000066",
                                            "width": 1,
                                            "align": "inner"
                                        }
                                    ],
                                    "opacity": 0
                                },
                                {
                                    "type": "text",
                                    "text": "A",
                                    "font": {
                                        "size": 7,
                                        "weight": "bold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "opacity": 0.7,
                                    "layout": {
                                        "frame": [
                                            "68%",
                                            "8%",
                                            "30%",
                                            "20%"
                                        ]
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": "B",
                                    "font": {
                                        "size": 7,
                                        "weight": "bold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "opacity": 0.7,
                                    "layout": {
                                        "frame": [
                                            "68%",
                                            "48%",
                                            "30%",
                                            "20%"
                                        ]
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": "R DIFF",
                                    "font": {
                                        "size": 8,
                                        "weight": "semibold"
                                    },
                                    "color": "@labelColor",
                                    "align": "center",
                                    "layout": {
                                        "frame": [
                                            "0%",
                                            "74%",
                                            "100%",
                                            "22%"
                                        ]
                                    }
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    }
};
