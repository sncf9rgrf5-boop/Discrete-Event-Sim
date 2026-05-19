import simpy
import random
import pandas as pd

STATIONS = ['Grill', 'Pizza', 'Salad', 'Sandwich', 'Sushi', 'Beverage']
STATION_PROBS = [0.25, 0.15, 0.10, 0.20, 0.15, 0.15]

class DiningHallSim:
    def __init__(self, env, num_servers, service_params, balk_threshold, max_patience):
        self.env = env
        self.service_params = service_params
        self.balk_threshold = balk_threshold
        self.max_patience = max_patience
        
        # Use PriorityResource for VIP handling and Breakdowns
        self.resources = {}
        for station, count in num_servers.items():
            self.resources[station] = simpy.PriorityResource(env, count)
            
        self.student_logs = []
        self.resource_busy_time = {station: 0.0 for station in num_servers.keys()}
        self.breakdown_logs = []

    def process_student(self, student_id, is_vip):
        arrival_time = self.env.now
        station_choice = random.choices(STATIONS, weights=STATION_PROBS)[0]
        resource = self.resources[station_choice]
        
        # Priority: 0 for VIP, 1 for Normal
        priority = 0 if is_vip else 1
        
        # BALKING
        if len(resource.queue) >= self.balk_threshold:
            self.log_student(student_id, arrival_time, station_choice, "Balked", 0, 0, 0, is_vip)
            return
            
        # Food Station Phase
        req_food_time = self.env.now
        with resource.request(priority=priority) as req:
            # RENEGING
            results = yield req | self.env.timeout(self.max_patience)
            
            if req not in results:
                wait_time = self.env.now - req_food_time
                self.log_student(student_id, arrival_time, station_choice, "Reneged", wait_time, 0, wait_time, is_vip)
                return
                
            # Service
            food_wait_time = self.env.now - req_food_time
            low, mode, high = self.service_params[station_choice]
            service_time = random.triangular(low, high, mode)
            yield self.env.timeout(service_time)
            self.resource_busy_time[station_choice] += service_time

        # Checkout Phase
        req_register_time = self.env.now
        with self.resources['Register'].request(priority=priority) as req:
            yield req
            register_wait_time = self.env.now - req_register_time
            
            low, mode, high = self.service_params['Register']
            register_service_time = random.triangular(low, high, mode)
            yield self.env.timeout(register_service_time)
            self.resource_busy_time['Register'] += register_service_time
            
        departure_time = self.env.now
        total_time = departure_time - arrival_time
        
        self.log_student(student_id, arrival_time, station_choice, "Completed", food_wait_time, register_wait_time, total_time, is_vip)

    def log_student(self, student_id, arrival_time, station, status, food_wait, reg_wait, total_time, is_vip):
        self.student_logs.append({
            'Student_ID': student_id,
            'Is_VIP': is_vip,
            'Arrival_Time': arrival_time,
            'Station': station,
            'Status': status,
            'Food_Wait_Time': food_wait,
            'Register_Wait_Time': reg_wait,
            'Total_Wait_Time': food_wait + reg_wait,
            'Total_System_Time': total_time
        })

def arrival_generator(env, sim, base_rate, peaks, vip_percentage):
    student_id = 0
    while True:
        current_time = env.now
        current_rate = base_rate
        
        for peak in peaks:
            if peak['start'] <= current_time <= peak['end']:
                midpoint = (peak['start'] + peak['end']) / 2
                half_width = (peak['end'] - peak['start']) / 2
                progress = 1 - abs(current_time - midpoint) / half_width
                current_rate = base_rate + (peak['rate'] - base_rate) * max(0, progress)
                break
                
        if current_rate <= 0:
            yield env.timeout(1.0)
            continue
            
        interarrival_time = random.expovariate(current_rate)
        yield env.timeout(interarrival_time)
        student_id += 1
        
        is_vip = random.random() < vip_percentage
        env.process(sim.process_student(student_id, is_vip))

def breakdown_generator(env, sim, station, mtbf, repair_time):
    """Simulates random equipment breakdowns using Priority -1 (Absolute Highest)"""
    while True:
        # Time until next breakdown
        yield env.timeout(random.expovariate(1.0 / mtbf))
        
        breakdown_start = env.now
        # Request with highest priority (-1) to jump the entire queue
        with sim.resources[station].request(priority=-1) as req:
            yield req
            # Equipment is broken, taking up capacity
            sim.breakdown_logs.append({'Station': station, 'Time': breakdown_start})
            yield env.timeout(repair_time)

def run_simulation(base_arrival_rate, peaks, num_servers, service_params, 
                   balk_threshold=10, max_patience=15, sim_time=720,
                   vip_percentage=0.0, mtbf=240, repair_time=30):
                   
    env = simpy.Environment()
    sim = DiningHallSim(env, num_servers, service_params, balk_threshold, max_patience)
                        
    env.process(arrival_generator(env, sim, base_arrival_rate, peaks, vip_percentage))
    
    # Add breakdowns to a specific high-load station, e.g., the Grill
    if mtbf > 0:
        env.process(breakdown_generator(env, sim, 'Grill', mtbf, repair_time))
        
    env.run(until=sim_time)
    
    df_logs = pd.DataFrame(sim.student_logs)
    if df_logs.empty:
        df_logs = pd.DataFrame(columns=['Student_ID', 'Is_VIP', 'Arrival_Time', 'Station', 'Status', 'Food_Wait_Time', 'Register_Wait_Time', 'Total_Wait_Time', 'Total_System_Time'])
    
    utilization = {}
    for station, count in num_servers.items():
        utilization[station] = min(1.0, sim.resource_busy_time[station] / (sim_time * max(1, count)))
    
    return df_logs, utilization, sim.breakdown_logs
