package com.lwangpan.liora.familyhub.presentation

import java.time.LocalDate
import java.time.MonthDay
import java.time.Period
import java.time.temporal.ChronoUnit

data class ChildAgeSummary(
    val years: Int,
    val months: Int,
    val daysUntilBirthday: Long,
)

object ChildAgeCalculator {
    fun calculate(birthDate: LocalDate, today: LocalDate): ChildAgeSummary {
        require(!today.isBefore(birthDate))
        val age = Period.between(birthDate, today)
        val birthdayThisYear = MonthDay.from(birthDate).atYear(today.year)
        val nextBirthday = if (birthdayThisYear.isBefore(today)) {
            birthdayThisYear.plusYears(1)
        } else {
            birthdayThisYear
        }
        return ChildAgeSummary(
            years = age.years,
            months = age.months,
            daysUntilBirthday = ChronoUnit.DAYS.between(today, nextBirthday),
        )
    }
}
