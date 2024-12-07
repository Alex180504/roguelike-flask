# Inspired by the code posted on http://www.adammil.net/blog/v125_roguelike_vision_algorithms.html
class Slope:
    def __init__(self, y: int, x: int):
        self.y = y
        self.x = x
        
    def greater(self, y: int, x: int) -> bool:
        return self.y * x > self.x * y
        
    def greater_or_equal(self, y: int, x: int) -> bool:
        return self.y * x >= self.x * y
        
    def less(self, y: int, x: int) -> bool:
        return self.y * x < self.x * y

# Calculate Y coordinate from slope
def calculate_y_coord(slope: Slope, x: int) -> int:
    if slope.x == 1:
        return x
    return ((x * 2 - 1) * slope.y + slope.x) // (slope.x * 2)

# Transform coordinates based on octant
def transform_octant(x: int, y: int, octant: int) -> tuple:
    match octant:
        case 0: return (x, -y)
        case 1: return (y, -x)
        case 2: return (-y, -x)
        case 3: return (-x, -y)
        case 4: return (-x, y)
        case 5: return (-y, x)
        case 6: return (y, x)
        case 7: return (x, y)
    return (0, 0)

# Compute FOV for one octant
def compute_octant(octant: int, origin_x: int, origin_y: int, range_limit: int, x: int, top: Slope, bottom: Slope, blocks_light, set_visible, get_distance):
    for x_coord in range(x, range_limit + 1):
        # Calculate top and bottom cell coordinates
        top_y = calculate_y_coord(top, x_coord)
        bottom_y = calculate_y_coord(bottom, x_coord)
        
        was_opaque = -1  # -1: not set, 0: clear, 1: blocked
        
        # Check cells in column
        for y_coord in range(top_y, bottom_y - 1, -1):
            pos = transform_octant(x_coord, y_coord, octant)
            cur_x = origin_x + pos[0]
            cur_y = origin_y + pos[1]
            
            # Skip if out of range
            if get_distance(x_coord, y_coord) > range_limit:
                continue
                
            # Get cell opacity
            is_opaque = blocks_light(cur_x, cur_y)
            
            # Handle visibility
            is_visible = is_opaque or (
                (y_coord != top_y or top.greater(y_coord * 4 - 1, x_coord * 4 + 1)) and 
                (y_coord != bottom_y or bottom.less(y_coord * 4 + 1, x_coord * 4 - 1))
            )
            if is_visible:
                set_visible(cur_x, cur_y)
            
            # Handle transitions
            if x_coord != range_limit:
                if is_opaque:
                    if was_opaque == 0:
                        ny = y_coord * 2 + 1
                        nx = x_coord * 2
                        if not blocks_light(cur_x, cur_y + 1):
                            ny -= 1
                            
                        if top.greater(ny, nx):
                            if y_coord == bottom_y:
                                bottom = Slope(ny, nx)
                                break
                            else:
                                compute_octant(octant, origin_x, origin_y, range_limit,
                                             x_coord + 1, top, Slope(ny, nx),
                                             blocks_light, set_visible, get_distance)
                        else:
                            if y_coord == bottom_y:
                                return
                    was_opaque = 1
                else:
                    if was_opaque > 0:
                        nx = x_coord * 2
                        ny = y_coord * 2 + 1
                        if blocks_light(cur_x + 1, cur_y + 1):
                            nx += 1
                        if bottom.greater_or_equal(ny, nx):
                            return
                        top = Slope(ny, nx)
                    was_opaque = 0
                    
        if was_opaque != 0:
            break

# Compute field of view from origin point
def compute_fov(origin_x: int, origin_y: int, blocks_light, set_visible, get_distance, range_limit: int):
    # Set origin visible
    set_visible(origin_x, origin_y)
    
    # Compute FOV for each octant
    for octant in range(8):
        compute_octant(octant, origin_x, origin_y, range_limit, 1, Slope(1,1), Slope(0,1), blocks_light, set_visible, get_distance)