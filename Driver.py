from Car import Car
from Violation import Violation

class Driver:
    def __init__ (self, fullname: str, birth_day: str, ID_number: int):
        self.__full_name = None
        self.__birth_day = None
        self.__ID_number = None
        self.__cars = []
        self.__violations = []

        self.set_fullname(fullname)
        self.set_birth_day(birth_day)
        self.set_ID_number(ID_number)

    def get_fullname(self) -> str:
        return self.__fullname
    
    def get_birth_day(self) -> str:
        return self.__birth_day
    
    def get_ID_number(self) -> int:
        return self.__ID_number
    
    def get_cars(self) -> list:
        return self.__cars
    
    def get_violations(self) -> list:
        return self.__violations
    
    def get_all(self) -> set:
        cars_str = ", ".join(str(car) for car in self.__cars)
        violations_str = "\n".join(str(violation) for violation in self.__violations)
        
        return (self.__fullname, self.__birth_day, self.__ID_number, cars_str, violations_str)
    
    def set_fullname(self, fullname: str):
        self.__fullname = fullname.strip()

    def set_birth_day(self, birth_day: str):
        self.__birth_day = birth_day.strip()

    def set_ID_number(self, ID_number: int):
        self.__ID_number = ID_number
    
    def set_car(self, car: Car):
        self.__cars.append(car)
    
    def set_violation(self, violation: Violation):
        self.__violations.append(violation)