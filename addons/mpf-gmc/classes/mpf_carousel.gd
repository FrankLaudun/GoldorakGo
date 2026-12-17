class_name MPFCarousel
extends Control

## Shows and hides child nodes based on the selection of an MPF Carousel mode.
##
## Each child of this Node should have a name matching one of `the selectable_items`
## in the carousel's mode code.
##
## @tutorial: https://missionpinball.org/gmc/reference/mpf-carousel/

## The name of the MPF mode that uses Carousel as its custom mode code.
@export var carousel_name: String
@warning_ignore("shadowed_global_identifier")
var log: GMCLogger


func _enter_tree():
	# Create a log
	self.log = preload("res://addons/mpf-gmc/scripts/log.gd").new("Carousel<%s:%s>" % [self.name, carousel_name])

func _ready():
	for c in self.get_children():
		c.hide()
	if not carousel_name:
		self.log.info("Carousel node does not have a carousel_name property defined. Using '%s' as fallback.", self.name)
		carousel_name = self.name
	if not carousel_name in MPF.game.active_modes and OS.has_feature("debug"):
		self.log.warning("No active mode '%s', carousel will not function until that mode is active.", [carousel_name])
	MPF.server.carousel_item_highlighted.connect(self._on_item_highlighted)
	var last_item = MPF.server.last_carousel_item_highlighted
	if last_item.get("carousel") == carousel_name:
		_on_item_highlighted(last_item)

func _on_item_highlighted(payload: Dictionary) -> void:
	if payload.get("carousel") != self.carousel_name:
		self.log.debug("GMC node carousel_name does not match carousel_item_highlighted parameter carousel '%s', ignoring.", payload.get("carousel"))
		return

	self.log.debug("Carousel looking for child matching name '%s'", payload.item)

	for c in self.get_children():
		c.show()

		var tint = c.modulate
		if c.name == payload.item:
			tint.a = 1.0
			self.log.debug("Showing selected carousel child '%s'", c.name)
		else:
			tint.a = 0.65

		c.modulate = tint
