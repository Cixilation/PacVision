import cv2
import numpy as np
import pyautogui  # For simulating key presses

def detect_skin(frame):
    # Convert to HSV color space
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # Define range for skin color in HSV
    lower_skin = np.array([0, 20, 70], dtype=np.uint8)
    upper_skin = np.array([20, 255, 255], dtype=np.uint8)
    
    # Create a binary mask
    mask = cv2.inRange(hsv, lower_skin, upper_skin)
    
    # Noise removal
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.dilate(mask, kernel, iterations=1)
    mask = cv2.erode(mask, kernel, iterations=1)
    
    return mask

def main():
    cap = cv2.VideoCapture(0)
    
    # Define screen regions for WASD controls
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Simple regions: left=A, right=D, top=W, bottom=S
    left_region = (0, 0, frame_width//3, frame_height)
    center_region = (frame_width//3, 0, frame_width*2//3, frame_height)
    right_region = (frame_width*2//3, 0, frame_width, frame_height)
    top_region = (0, 0, frame_width, frame_height//3)
    bottom_region = (0, frame_height*2//3, frame_width, frame_height)
    
    current_key = None
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        # Mirror the frame for intuitive control
        frame = cv2.flip(frame, 1)
        
        # Get skin mask
        skin_mask = detect_skin(frame)
        
        # Find contours of the skin regions
        contours, _ = cv2.findContours(skin_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Find the largest contour (likely the hand)
        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            if cv2.contourArea(largest_contour) > 5000:  # Minimum area threshold
                # Find the centroid of the contour
                M = cv2.moments(largest_contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    
                    # Draw a circle at the centroid
                    cv2.circle(frame, (cx, cy), 10, (0, 255, 0), -1)
                    
                    # Determine which key to press based on hand position
                    new_key = None
                    if cx < frame_width//3:
                        new_key = 'a'  # left
                    elif cx > frame_width*2//3:
                        new_key = 'd'  # right
                    elif cy < frame_height//3:
                        new_key = 'w'  # up
                    elif cy > frame_height*2//3:
                        new_key = 's'  # down
                    
                    # Only trigger key changes
                    if new_key != current_key:
                        # release previous key
                        if current_key:
                            pyautogui.keyUp(current_key)
                            print(f"Released: {current_key}")
                        # press new key
                        if new_key:
                            pyautogui.keyDown(new_key)
                            print(f"Pressed: {new_key}")
                        # update state
                        current_key = new_key
        
        # Display regions
        cv2.rectangle(frame, (left_region[0], left_region[1]), 
                     (left_region[0]+left_region[2], left_region[1]+left_region[3]), (255,0,0), 2)
        cv2.rectangle(frame, (right_region[0], right_region[1]), 
                     (right_region[0]+right_region[2], right_region[1]+right_region[3]), (255,0,0), 2)
        # Overlay current key on frame
        display_key = current_key.upper() if current_key else '-'
        cv2.putText(frame, f"Key: {display_key}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2, cv2.LINE_AA)
        
        # Display results
        cv2.imshow('Frame', frame)
        cv2.imshow('Skin Mask', skin_mask)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    # Release current key if any
    if current_key:
        pyautogui.keyUp(current_key)
        
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()