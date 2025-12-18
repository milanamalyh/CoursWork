class Car:
    def __init__(self, car_number: str, brand: str, year: int, color: str, last_inspection: str):
        self.__car_number = None
        self.__brand = None
        self.__year = None
        self.__color = None
        self.__last_inspection = None

        self.set_brand(brand)
        self.set_year(year)
        self.set_color(color)
        self.set_car_number(car_number)
        self.set_last_inspection(last_inspection)
    
    def get_car_number(self) -> str:
        return self.__car_number
    
    def get_brand(self) -> str:
        return self.__brand
    
    def get_year(self) -> int:
        return self.__year
    
    def get_color(self) -> str:
        return self.__color

    def get_last_inspection(self) -> str:
        return self.__last_inspection
    
    def get_all(self) -> set:
        return(self.__car_number, self.__brand, self.__year, self.__color, self.__last_inspection)
    
    def set_car_number(self, car_number: str):
        self.__car_number = car_number.strip()
    
    def set_brand(self, brand: str):
        self.__brand = brand.strip()
    
    def set_year(self, year: int):
        self.__year = year
    
    def set_color(self, color: str):
        self.__color = color.strip()
    
    def set_last_inspection(self, last_inspection: str):
        self.__last_inspection = last_inspection.strip()

    def __str__(self):
        return f"{self.__brand} {self.__color} ({self.__car_number})"
    
    def __repr__(self):
        return self.__str__()